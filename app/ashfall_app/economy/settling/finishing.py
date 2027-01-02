"""A round that a rule began on a line of a later stretch, once another rule or the mix would have the hands: it runs to its end first (SC75)."""
from collections.abc import Callable
from dataclasses import replace
from fractions import Fraction

from ...design.ids import PLAYER
from ...engine.core.ids import CardId
from ..cards import paces, state_of
from ..limits.rooms import RULED
from ..stages import started_once
from ..hands.claims import going
from ..loads.laying import beside
from ..shares import NONE
from ..state import Day, Economy, NeedIs, Queued, QueuedHours, QueuedRun, QueuedTap, TapRule
from ..stores import Town
from ..hands import line_runs
from ..answered import credit, had_turn, picked, rules_turn
from ..hands.days import begun, credited, waits_of
from ..hands.heads import away, over_next, tappable, waiting_rules
from ..hands.line_runs import Each, can_begin, length, put_in, rate_of, run_now, running, whole
from ..hands.mixes import Runs, retired, rule_holds, ruled, runs, waiting
from ..hands.times import OF, TIMES, WORKED, cut_rounds, round_on
from .notch import mark_after
from .spans import moved, reaches


def ruled_round(economy: Economy) -> CardId | None:
    """The line of a rule's round that is begun and not over, while the rule has the hands on it. The rest of one that was left counts only
    once they have put something in again."""
    line = next((CardId(name.removeprefix(RULED)) for name, put in economy.tallies.items() if name.startswith(RULED) and put), None)
    if line is None:
        return None
    done, whole = _of_round(economy, line)
    return line if 0 < done < whole else None


def ruled_tally(town: Town) -> dict[str, int]:
    """As `mixes.ruled`, but a round that a rule has begun keeps its tally though the rule's mark has let go (SC75): `finishing` then
    takes it to its end. Where it couldn't go on, as with no room left, it goes as before."""
    line, day = ruled_round(town.economy), town.economy.days.get(PLAYER, Day(None))
    if line is None or day.tap is not None or not any(
            isinstance(rule, TapRule) and rule.card == line and not _need_over(town, day, n) for n, rule in enumerate(day.rules)):
        return ruled(town)
    goes_on = town.facts.holds(town.plan.catalogue.cards[line].when) and not retired(town, line) and can_begin(town, line)
    return {RULED + line: 1} if goes_on else ruled(town)


def _need_over(town: Town, day: Day, n: int) -> bool:
    """A need that the rule at that position waits on is over, which ends its round at once."""
    return any(off and isinstance(when, NeedIs) for when, off in zip(waits_of(day.rules[n]), waiting(town, day, n)))


def ruled_card(economy: Economy) -> CardId | None:
    """The card that a rule has the hands on: no entry of the queue counts its round or step."""
    tap = economy.days.get(PLAYER, Day(None)).tap
    if tap is None:
        return ruled_round(economy)
    return None if running(economy) or begun(economy.orders.queue, tap) is not None else tap


def _ruled_under_way(town: Town, card: CardId) -> bool:
    """A rule has a round or a step of the card begun and not over, with the hands on it or not."""
    economy, day = town.economy, town.economy.days.get(PLAYER, Day(None))
    if card in day.bars or RULED + card in economy.tallies and economy.tallies.get(WORKED + card, 0) > 0 and not run_now(economy):
        return True
    if begun(economy.orders.queue, card) is not None or not any(isinstance(rule, TapRule) and rule.card == card for rule in day.rules):
        return False
    job, work = town.plan.catalogue.cards[card], state_of(economy, card).work
    return day.tap == card and not running(economy) or not job.standing and not started_once(job) and work is not None and work.start_value > 0


def joined_late(town: Town, before: tuple[Queued, ...]) -> Economy:
    """The town's economy with what the player has just added marked, where a rule had a round of the job under way (952). A job that was
    in the list before keeps what it had."""
    had = {entry.card for entry in before if isinstance(entry, QueuedTap | QueuedRun) and not entry.before_rules}
    queue = tuple(
        replace(entry, rule_first=True)
        if isinstance(entry, QueuedTap | QueuedRun) and not entry.before_rules and entry.card not in had and _ruled_under_way(town, entry.card) else entry
        for entry in town.economy.orders.queue)
    return replace(town.economy, orders=replace(town.economy.orders, queue=queue))


def rules_alone(town: Town, under: bool = False) -> tuple[Town, Runs]:
    """As it is once the hands leave what they are on, with nothing in Next and no mix of the player's own, and what runs then. The rules under Next
    are left out while something there can have the hands, but not with `under`."""
    economy, day = town.economy, town.economy.days.get(PLAYER, Day(None))
    cards = economy.cards
    if day.tap is not None and day.tap in cards and not started_once(town.plan.catalogue.cards[day.tap]):
        cards = {**cards, day.tap: replace(cards[day.tap], tapped=False)}
    alone = replace(waiting_rules(town, day), tap=None, step=None, active=None)
    if alone.under and not under:
        alone = over_next(replace(town, economy=replace(economy, cards=cards, days={**economy.days, PLAYER: alone})), alone)
    bare = replace(town, economy=replace(economy, cards=cards, orders=replace(economy.orders, queue=()), days={**economy.days, PLAYER: alone}))
    return bare, runs(bare, PLAYER)


def next_ruled(town: Town, under: bool = False) -> CardId | None:
    """The job that the first rule that holds and can run gives the hands to, where that isn't a mix."""
    bare, now = rules_alone(town, under)
    day = bare.economy.days[PLAYER]
    for n, rule in enumerate(day.rules):
        if n == now.by:
            return now.card
        if isinstance(rule, TapRule) and rule_holds(bare, day, n):
            card = town.plan.catalogue.cards[rule.card]
            if not card.standing and not card.passes and tappable(bare, card) and not away(bare, card):
                return card.id
    return None


def rule_due(town: Town, under: bool = False) -> bool:
    """A rule has the hands, or would have them once they are free. One that goes after Next doesn't count, but for a tap, which goes before both (`under`)."""
    return next_ruled(town, under) is not None or rules_alone(town, under)[1].mix is not None


def first_picked(town: Town) -> QueuedTap | QueuedHours | None:
    """The first entry that an answer put in Next and that can start, of those that want the player's hands. Any other is passed over and has no turn."""
    return next((e for e in town.economy.orders.queue if picked(e) and not beside(town, e) and not town.cant_start(town, e)), None)


def _mix_turn(town: Town, each: Each) -> tuple[Fraction, int] | None:
    """The round that a rule's mix has before the next step of what an answer picked: the pace of the job that has the most of the player's hands, and
    what is left of its round, or of its step. No pace, and nothing left, where none of its jobs has a round. None: no mix has such a turn now."""
    if not rules_turn(town.economy) or first_picked(town) is None or going(town.economy) or town.economy.days.get(PLAYER, Day(None)).tap is not None:
        return None
    if (now := runs(town, PLAYER)).mix is None or now.by is None:
        return None
    hands = each.get(PLAYER, {})
    for card in sorted(hands, key=lambda card: -hands[card]):
        job = town.plan.catalogue.cards[card]
        if (on := round_on(town, each, job)) is not None:
            return rate_of(town, each, card), on[1] - on[0]
        work = state_of(town.economy, card).work
        end = mark_after(town, job, work.start_value) if work else None
        pace = paces(town, {card: sum((of.get(card, NONE) for of in each.values()), NONE)}).get(card)
        if work is not None and end is not None and pace is not None and pace[0] > 0:
            return pace[0], end - work.start_value
    return NONE, 0


def _of_round(economy: Economy, line: CardId) -> tuple[int, int]:
    return economy.tallies.get(WORKED + line, 0), economy.tallies.get(WORKED + line + OF, 0)


def finishing(town: Town, called: Callable[[Town], Economy]) -> Economy:
    """The hands stay on the line by `Day.tap`, with what is done of its round in `Day.bars`, as on one that was tapped. `called` gives them to
    the first rule on a card."""
    economy, day = town.economy, town.economy.days.get(PLAYER, Day(None))
    line = ruled_round(economy)
    if line is None or day.tap is not None or going(economy) or runs(replace(town, economy=called(town)), PLAYER).card == line:
        return economy
    return kept_on(town, line)


def kept_on(town: Town, line: CardId) -> Economy:
    economy, day = town.economy, town.economy.days[PLAYER]
    done, whole = _of_round(economy, line)
    bar = max(0, length(town, QueuedRun(line)) - (whole - done))
    after = replace(economy, days={**economy.days, PLAYER: replace(day, tap=line, bars={**day.bars, line: bar})})
    return after if can_begin(replace(town, economy=after), line) else economy


def _asked_line(economy: Economy) -> CardId | None:
    """The line of a later stretch that a rule has the hands on with no tap, while Next asks for it too."""
    line = next((CardId(name.removeprefix(RULED)) for name in economy.tallies if name.startswith(RULED)), None)
    if line is None or run_now(economy):
        return None
    queue = economy.orders.queue
    return line if rules_turn(economy) or credited(queue, economy.days.get(PLAYER, Day(None)), line) != queue else None


def _still(town: Town, line: CardId) -> int:
    tallies = town.economy.tallies
    return tallies.get(WORKED + line + OF, whole(town, town.plan.catalogue.cards[line])) - tallies.get(WORKED + line, 0)


def full_at(town: Town, each: Each) -> int | None:
    """When the round ends that the hands are on. Of a rule's line with no tap only while Next asks for it: nothing else reads that end."""
    if turn := _mix_turn(town, each):
        return reaches(turn[0], town.economy.time, turn[1])
    if (line := _asked_line(town.economy)) is None:
        return line_runs.full_at(town, each)
    return reaches(rate_of(town, each, line), town.economy.time, _still(town, line))


def counted(town: Town, each: Each, to: int) -> Economy:
    """As line_runs.counted, and with the entry of Next that such a rule's round is, once that is over (951)."""
    economy = town.economy
    if (turn := _mix_turn(town, each)) and moved(turn[0], economy.time, to) >= turn[1]:
        return had_turn(economy)
    if (line := _asked_line(economy)) is None or put_in(town, each, line, to) < _still(town, line):
        return line_runs.counted(town, each, to)
    return credit(economy, line)


def cut_asked(town: Town, each: Each) -> Economy:
    """The town's economy once the need is over that such a rule's round is for: the round counts as done (941), for its entry too. A rule's mix that has no
    round to do keeps nothing that an answer picked waiting."""
    if (turn := _mix_turn(town, each)) and not turn[1]:
        return had_turn(town.economy)
    line = _asked_line(town.economy)
    return town.economy if line is None or WORKED + line + TIMES not in cut_rounds(town) else credit(town.economy, line)
