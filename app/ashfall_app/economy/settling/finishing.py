"""A round that a rule began on a line of a later stretch, once another rule or the mix would have the hands: it runs to its end first (SC75)."""
from collections.abc import Callable
from dataclasses import replace

from ...design.ids import PLAYER
from ...engine.core.ids import CardId
from ..limits.rooms import RULED
from ..stages import started_once
from ..state import Day, Economy, Queued, QueuedRun, TapRule
from ..stores import Town
from ..hands import line_runs
from ..hands.days import begun, credited
from ..hands.heads import away, tappable
from ..hands.line_runs import Each, can_begin, length, put_in, rate_of, run_now, running, whole
from ..hands.mixes import Runs, before_next, rule_holds, runs
from ..hands.times import OF, TIMES, WORKED, cut_rounds
from .spans import reaches


def ruled_round(economy: Economy) -> CardId | None:
    """The line of a rule's round that is begun and not over, while the rule has the hands on it."""
    line = next((CardId(name.removeprefix(RULED)) for name in economy.tallies if name.startswith(RULED)), None)
    if line is None:
        return None
    done, whole = _of_round(economy, line)
    return line if 0 < done < whole else None


def ruled_card(economy: Economy) -> CardId | None:
    """The card that a rule has the hands on: no entry of the queue counts its round or step."""
    tap = economy.days.get(PLAYER, Day(None)).tap
    if tap is None:
        return ruled_round(economy)
    return None if running(economy) or begun(economy.orders.queue, tap) is not None else tap


def rules_alone(town: Town) -> tuple[Town, Runs]:
    """As it is once the hands leave what they are on, with nothing in Next and no mix of the player's own, and what runs then."""
    economy, day = town.economy, town.economy.days.get(PLAYER, Day(None))
    cards = economy.cards
    if day.tap is not None and day.tap in cards and not started_once(town.plan.catalogue.cards[day.tap]):
        cards = {**cards, day.tap: replace(cards[day.tap], tapped=False)}
    alone = replace(before_next(town, day), tap=None, step=None, active=None)
    bare = replace(town, economy=replace(economy, cards=cards, orders=replace(economy.orders, queue=()), days={**economy.days, PLAYER: alone}))
    return bare, runs(bare, PLAYER)


def next_ruled(town: Town) -> CardId | None:
    """The job that the first rule that holds and can run gives the hands to, where that isn't a mix."""
    bare, now = rules_alone(town)
    day = bare.economy.days[PLAYER]
    for n, rule in enumerate(day.rules):
        if n == now.by:
            return now.card
        if isinstance(rule, TapRule) and rule_holds(bare, day, n):
            card = town.plan.catalogue.cards[rule.card]
            if not card.standing and not card.passes and tappable(bare, card) and not away(bare, card):
                return card.id
    return None


def rule_due(town: Town) -> bool:
    """A rule has the hands, or would have them once they are free. One that goes after Next doesn't count."""
    return next_ruled(town) is not None or rules_alone(town)[1].mix is not None


def _of_round(economy: Economy, line: CardId) -> tuple[int, int]:
    return economy.tallies.get(WORKED + line, 0), economy.tallies.get(WORKED + line + OF, 0)


def finishing(town: Town, called: Callable[[Town], Economy]) -> Economy:
    """The hands stay on the line by `Day.tap`, with what is done of its round in `Day.bars`, as on one that was tapped. `called` gives them to
    the first rule on a card."""
    economy, day = town.economy, town.economy.days.get(PLAYER, Day(None))
    line = ruled_round(economy)
    if line is None or day.tap is not None or runs(replace(town, economy=called(town)), PLAYER).card == line:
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
    return None if credited(queue, economy.days.get(PLAYER, Day(None)), line) == queue else line


def _still(town: Town, line: CardId) -> int:
    tallies = town.economy.tallies
    return tallies.get(WORKED + line + OF, whole(town, town.plan.catalogue.cards[line])) - tallies.get(WORKED + line, 0)


def full_at(town: Town, each: Each) -> int | None:
    """When the round ends that the hands are on. Of a rule's line with no tap only while Next asks for it: nothing else reads that end."""
    if (line := _asked_line(town.economy)) is None:
        return line_runs.full_at(town, each)
    return reaches(rate_of(town, each, line), town.economy.time, _still(town, line))


def counted(town: Town, each: Each, to: int) -> Economy:
    """As line_runs.counted, and with the entry of Next that such a rule's round is, once that is over (951)."""
    economy = town.economy
    if (line := _asked_line(economy)) is None or put_in(town, each, line, to) < _still(town, line):
        return line_runs.counted(town, each, to)
    queue = credited(economy.orders.queue, economy.days[PLAYER], line)
    return replace(economy, orders=replace(economy.orders, queue=queue))


def cut_asked(town: Town) -> tuple[Queued, ...]:
    """The queue once the need is over that such a rule's round is for: the round counts as done (941), for its entry too."""
    line = _asked_line(town.economy)
    queue = town.economy.orders.queue
    return queue if line is None or WORKED + line + TIMES not in cut_rounds(town) else credited(queue, town.economy.days[PLAYER], line)
