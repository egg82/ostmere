"""A tap while another card has the player's hands (main's design/orders/cure-cut-in.txt, "CURE CUT-IN")."""
from collections.abc import Set
from dataclasses import replace

from ...design.cards import Card
from ...design.ids import PLAYER, PersonId
from ...engine.core.ids import CardId
from ..cardlife.aside import on_the_way
from ..cardlife.comes_round import called_off
from ..cardlife.parties import comes_off
from ..cards import Wait, all_day, send, start, state_of, waits
from ..changes import unlaid
from ..loads.laying import laid
from ..loads.lying import by_load
from ..settling.finishing import joined_late, rule_due, ruled_card, ruled_round
from ..settling.once import once
from ..needs.cures import cures_shown
from ..stages import counts_taps, started_once, takes_hands, under_way
from ..state import Day, Economy, Queued, QueuedHours, QueuedMix, QueuedRun, QueuedTap, TapRule
from ..stores import Town
from .by_share import lent
from .claims import going
from .days import begun, one_off, placed, same_job
from .line_runs import can_begin, running, sent_again, tapped
from .mixes import in_hand, rule_holds


def busy_with(town: Town) -> CardId | None:
    """The card that has the hands: one that was tapped, or a line that a rule or an entry runs. A mix has them for nobody."""
    return in_hand(town, town.economy.days.get(PLAYER, Day(None)))


def line_held(town: Town, card: Card) -> CardId | None:
    """The card, a line's run too, that keeps the hands from a tap of this line."""
    busy = busy_with(town)
    return busy if busy and card.standing and busy != card.id and not cuts_in(town, card) else None


@once
def cuts_in(town: Town, card: Card) -> bool:
    """A tap of it takes the hands from the card that has them: a cure does, and a card that glows, from what goes on by itself afterwards.
    Any other waits for the end of the step or the round."""
    busy = busy_with(town)
    if busy is None:
        return bool(going(town.economy)) and ready(town, card) and (fresh_glow(town, card) or cures_shown(town, card))
    if busy == card.id or busy in all_day(town) or not ready(town, card):
        return False
    return _goes_over(town, card, busy)


def _goes_over(town: Town, card: Card, busy: CardId) -> bool:
    return (fresh_glow(town, card) and not _by_tap(town.economy, busy)
            or cures_shown(town, card) and not cures_shown(town, town.plan.catalogue.cards[busy]))


def fresh_glow(town: Town, card: Card) -> bool:
    """It is marked to glow, and was never done."""
    return card.glows and state_of(town.economy, card.id).stage == 0


def ordered(economy: Economy, card: CardId) -> bool:
    """An entry of the queue has it, or a rule of the player's, one that is off too."""
    return (any(isinstance(entry, QueuedTap | QueuedRun) and entry.card == card for entry in economy.orders.queue)
            or any(isinstance(rule, TapRule) and rule.card == card for rule in economy.days.get(PLAYER, Day(None)).rules))


def _by_tap(economy: Economy, busy: CardId) -> bool:
    """The player tapped for what the hands are on now. A tap from before an entry was kept of each has neither an entry nor a rule."""
    queue, now = economy.orders.queue, running(economy)
    on = now[0] if now else begun(queue, busy)
    entry = None if on is None else queue[on]
    return entry.taps > 0 if isinstance(entry, QueuedTap | QueuedRun) else not ordered(economy, busy)


def ready(town: Town, card: Card) -> bool:
    """A tap of it would have the hands, were they free."""
    if card.standing:
        return can_begin(town, card.id)
    return takes_hands(card, town.facts) and (waits(town, card) == (Wait.TAP,) or lent(town, card))


def sent(town: Town, card: CardId, people: tuple[PersonId, ...]) -> Economy:
    return joined_late(replace(town, economy=_sent(town, card, people)), town.economy.orders.queue)


def _sent(town: Town, card: CardId, people: tuple[PersonId, ...]) -> Economy:
    """`send`, after the card that is cut in on has given up the hands. A tap for the hands is one time more in Next: in front and begun now, or
    last while a step or a round has them."""
    job = town.plan.catalogue.cards[card]
    if by_load(job):
        return laid(town, job)
    stops = not people and (job.stages is None or job.between is not None) and comes_off(town, job)
    if not people and counts_taps(job, town.facts):
        if waits_its_turn(town, job):
            return _with(town.economy, _lined_up(town, QueuedTap(card, taps=1)))
        town = replace(town, economy=_cut(town, card) if cuts_in(town, job) else town.economy)
        town = begin(replace(town, economy=_with(town.economy, add_first(town.economy.orders.queue, QueuedTap(card, taps=1)))), QueuedTap(card))
    economy = send(town.economy, card, people, stops)
    economy = economy if people else hands_on(replace(town, economy=economy), job)
    return unlaid(replace(town, economy=economy), card) if stops and called_off(state_of(economy, card), job) else economy


def waits_its_turn(town: Town, card: Card) -> bool:
    """The hands are on a step or a round, this card's own too, that a tap of it doesn't cut in on."""
    if going(town.economy):
        return not cuts_in(town, card)
    if busy_with(town) is None and (line := ruled_round(town.economy)) is not None:
        return not (ready(town, card) and _goes_over(town, card, line))
    return busy_with(town) is not None and not cuts_in(town, card)


def takes_now(town: Town, card: Card) -> bool:
    """A tap of it takes the hands now from another card that has them, a rule's round too, or, while none has them, would from one
    that was tapped first."""
    if going(town.economy):
        return cuts_in(town, card)
    has = busy_with(town) or ruled_round(town.economy)
    if has is None:
        return ready(town, card) and cures_shown(town, card)
    return has != card.id and not waits_its_turn(town, card)


def add_first(queue: tuple[Queued, ...], entry: QueuedTap | QueuedRun) -> tuple[Queued, ...]:
    return (_one_more(queue[0], entry), *queue[1:]) if queue and _joins(queue[0], entry) else (entry, *queue)


def add_last(queue: tuple[Queued, ...], entry: QueuedTap | QueuedRun) -> tuple[Queued, ...]:
    return (*queue[:-1], _one_more(queue[-1], entry)) if queue and _joins(queue[-1], entry) else (*queue, entry)


def _joins(there: Queued, entry: Queued) -> bool:
    if isinstance(there, QueuedRun) and isinstance(entry, QueuedRun) and there.done and entry.done:
        return False
    return same_job(there, entry) and not (isinstance(there, QueuedTap) and there.answered) and placed((there, entry)) is None


def _lined_up(town: Town, entry: QueuedTap | QueuedRun) -> tuple[Queued, ...]:
    """The queue with a tap that waits: it takes the place before the rules, in front of all but what is under way, if a rule holds and none is
    there, and else it is last (914). A step of an answer's hours holds it off as a rule's round does, rule or no rule."""
    economy = town.economy
    queue, now, tap, hours = economy.orders.queue, running(economy), busy_with(town), going(economy)
    if placed(queue) is not None or not (hours or rule_due(town, under=True)):
        return add_last(queue, entry)
    on = queue.index(hours) if hours else now[0] if now else begun(queue, tap) if tap else None
    n = 0 if on is None else on + 1
    return (*queue[:n], replace(entry, before_rules=True, rule_first=not hours and ruled_card(economy) is None), *queue[n:])


def tap_it(town: Town, card: CardId) -> Economy:
    """An entry or a rule taps it."""
    there = replace(town.economy, cards={**town.economy.cards, card: replace(state_of(town.economy, card), tapped=True)})
    return hands_on(replace(town, economy=there), town.plan.catalogue.cards[card])


def _one_more(there: Queued, entry: QueuedTap | QueuedRun) -> Queued:
    if isinstance(there, QueuedRun) and isinstance(entry, QueuedRun) and entry.done:
        there = replace(there, done=entry.done, of=entry.of)
    return there if isinstance(there, QueuedMix | QueuedHours) else replace(there, times=there.times + 1, taps=there.taps + entry.taps)


def begin(town: Town, entry: QueuedTap) -> Town:
    """The first entry of that job has its own step under way from now on."""
    queue, stage = town.economy.orders.queue, state_of(town.economy, entry.card).stage
    n = next(n for n, one in enumerate(queue) if same_job(one, entry))
    return replace(town, economy=_with(town.economy, (*queue[:n], replace(entry if isinstance(queue[n], QueuedMix) else queue[n], began=stage, rule_first=False), *queue[n + 1:])))


def _with(economy: Economy, queue: tuple[Queued, ...]) -> Economy:
    return replace(economy, orders=replace(economy.orders, queue=queue))


def hands_on(town: Town, card: Card) -> Economy:
    """The card is tapped. The player's hands go on it if it is a build of a later stretch, whose start alone puts nobody on it. The one way
    there, for the player's tap, Next and a rule."""
    economy = town.economy
    if not started_once(card) or not takes_hands(card, town.facts):
        return economy
    if not under_way(state_of(economy, card.id)) and not waits(town, card):
        economy = start(town, card)
    return replace(economy, days={**economy.days, PLAYER: replace(economy.days.get(PLAYER, Day(None)), tap=card.id)})


def queued(town: Town, queue: tuple[Queued, ...], starts: bool) -> Economy:
    new = joined_late(replace(town, economy=_queued(town, queue, starts)), town.economy.orders.queue)
    return given_back(replace(town, economy=new), town.economy.orders.queue)


def given_back(town: Town, was: tuple[Queued, ...]) -> Economy:
    """A job that is out of Next before it has begun gives its whole pile back, whether the player took it out or it left by itself (1103, 1110)."""
    listed = {entry.card for entry in town.economy.orders.queue if isinstance(entry, QueuedTap)}
    out = {entry.card for entry in was if isinstance(entry, QueuedTap)} - listed
    out = {card for card in out if state_of(town.economy, card).pile and not under_way(state_of(town.economy, card))}
    for card in sorted(out - on_the_way(town, out)):
        town = replace(town, economy=unlaid(town, card))
    return town.economy


def unpicked(town: Town, cards: Set[CardId]) -> Economy:
    """What a changed answer had put into Next leaves it, unless it has begun (1192). The player's own entry of the same job stays."""
    was = town.economy.orders.queue
    waiting = {card for card in cards if not under_way(state := state_of(town.economy, card)) and state.trip is None}
    left = tuple(e for e in was if not (isinstance(e, QueuedTap) and e.answered and e.began is None and e.card in waiting))
    return given_back(replace(town, economy=_with(town.economy, left)), was)


def _queued(town: Town, queue: tuple[Queued, ...], starts: bool) -> Economy:
    """The player's new list. If its first is a line that they tapped, that is one time more of it: at once if the hands are free or it cuts in, over
    a rule's mix too, or else last."""
    if not starts or not queue or not isinstance(queue[0], QueuedRun):
        return _with(town.economy, sent_again(town.economy, queue))
    economy, run = _with(town.economy, sent_again(town.economy, one_off(queue, 0))), QueuedRun(queue[0].card, taps=1)
    town, line = replace(town, economy=economy), town.plan.catalogue.cards[run.card]
    if waits_its_turn(town, line):
        return _with(economy, _lined_up(town, run))
    economy = _cut(town, run.card) if cuts_in(town, line) else economy
    return tapped(replace(town, economy=_with(economy, add_first(economy.orders.queue, run))), run.card)


def _put_back(town: Town, entry: Queued, others: tuple[Queued, ...]) -> tuple[Queued, ...]:
    """The queue with what was cut in on. While a rule holds, the rest of a tapped round has the place before the rules again, alone, and goes on
    before the rule's next one. If another tap has the place, or no rule holds, it is the first of Next (917)."""
    rest = replace(entry, began=None) if isinstance(entry, QueuedTap) else entry
    if isinstance(rest, QueuedMix | QueuedHours) or not rest.taps or placed(others) is not None or not rule_due(town, under=True):
        return (rest, *others)
    return (replace(rest, times=1, taps=1, before_rules=True), *one_off((rest,), 0), *others)


def _cut(town: Town, by: CardId) -> Economy:
    """The job that had the hands keeps what is done of it, and waits (`_put_back`): its entry with its times, or a new one at the front unless a rule that is on has it. A rule's round has its count in `Day.bars`, and gets no entry. A build stays started."""
    economy, day, busy = town.economy, town.economy.days.get(PLAYER, Day(None)), busy_with(town)
    if hours := going(economy):
        queue = tuple(replace(hours, to=None) if e == hours else e for e in economy.orders.queue)
        return replace(_with(economy, queue), days={**economy.days, PLAYER: replace(day, tap=by)})
    assert busy is not None
    job = town.plan.catalogue.cards[busy]
    queue, now = economy.orders.queue, running(economy)
    mine = now[0] if now else begun(queue, busy)
    if mine is not None:
        queue = _put_back(town, queue[mine], (*queue[:mine], *queue[mine + 1:]))
    days = {**economy.days, PLAYER: replace(day, tap=by)}
    if job.standing:
        return replace(_with(economy, queue), days=days)
    ruled = any(isinstance(rule, TapRule) and rule.card == busy and rule_holds(town, day, n) for n, rule in enumerate(day.rules))
    if mine is None and not ruled:
        queue = add_first(queue, QueuedTap(busy))
    return replace(_with(economy, queue), days=days, cards={**economy.cards, busy: replace(state_of(economy, busy), tapped=started_once(job))})
