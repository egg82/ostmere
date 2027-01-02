"""A rule or the head of the queue that taps a card (rulings 462 and 463)."""
from collections.abc import Iterable
from dataclasses import replace

from ...design.cards import ByParty, Card
from ...design.conditions import Atom, Condition, Fact, Facts, Join, Not, Op
from ...design.ids import OPENING, PLAYER
from ...engine.core.ids import CardId, StoreId
from ..cardlife.aside import set_aside
from ..cards import all_day, started, state_of
from ..limits import rule_lines
from ..loads.laying import beside, can_lay, laid, lay_turns, of_loads, taken
from ..loads.lying import by_load
from ..settling.closed import closed
from ..settling.finishing import counted as counted, finishing, full_at as full_at
from ..settling.free import start_turns
from ..settling.notch import stepped
from ..settling.place import goes_first, next_step, takes_turns
from ..shares import Table
from ..stages import finished, only_takes, runs_by_tap, started_once, takes_hands, under_way
from ..state import Day, Economy, Queued, QueuedHours, QueuedMix, QueuedRun, QueuedTap, TapRule
from ..stores import Town
from .by_share import lent
from .claims import claim_of, going
from .cut_in import begin, given_back, tap_it
from ..answered import credit, step_over, to_the_rules
from ..needs import helps
from .days import one_off, only
from .heads import away, before_next, gone, keeps_from_next, mix_jobs, next_takes, tappable
from .line_runs import bar_now, barless, begin_turns, can_begin, left, let_go, rest_of, running, tapped, untapped
from .mixes import Runs, controlling, retired, rule_holds, runs
from .pace import paced, stopped_at_home
from .until import done_turns, is_there, queued_share


PICKED_GONE = "picked_gone:"
"""Before the card's id in the tallies: it left Next without having started, which the strip still has to say."""
MIX_GONE = "mix_gone:"
"""As PICKED_GONE, before the id of a mix that left because none of its jobs can ever be done again (991)."""


def begins(town: Town) -> Economy:
    """What is done leaves the queue, every stage that can start does, and once none can, a rule taps, or else the queue."""
    for step in (paced, stepped, _left, closed, _bar_full, let_go, _stopped, _handed, _goes_first, _takes_turns, _finishing, set_aside, started, called, _laid_next, _next):
        if (economy := step(town)) != town.economy:
            return economy
    return town.economy


def _goes_first(town: Town) -> Economy:
    return goes_first(town, called)


def _takes_turns(town: Town) -> Economy:
    return takes_turns(town, called)


def _finishing(town: Town) -> Economy:
    return finishing(town, called)


def _stopped(town: Town) -> Economy:
    """The hands leave a job at home while the player stays away. What is done of it is kept, and goes on once they are back."""
    day = town.economy.days.get(PLAYER, Day(None))
    return town.economy if day.tap is None or day.tap not in stopped_at_home(town) or all_day(town) else untapped(town.economy)


def _handed(town: Town) -> Economy:
    """A card that has the player's whole day has the hands. Else a bar that a share began, or that was cut in on, has all of them once its
    card is tapped."""
    economy, day = town.economy, town.economy.days.get(PLAYER, Day(None))
    if (taken := all_day(town)) and day.tap != taken[0]:
        return _given_up(economy, day, taken[0])
    for card, state in economy.cards.items():
        job = town.plan.catalogue.cards[card]
        if day.tap is None and not going(economy) and state.tapped and not started_once(job) and takes_hands(job, town.facts) and under_way(state) and card not in stopped_at_home(town):
            return replace(economy, days={**economy.days, PLAYER: replace(day, tap=card)})
    return economy


def _given_up(economy: Economy, day: Day, to: CardId) -> Economy:
    """A run in front that the hands leave with nothing done of it has one time less."""
    head, *rest = economy.orders.queue or (None,)
    if isinstance(head, QueuedRun) and head.card == day.tap and not head.done:
        economy = replace(economy, orders=replace(economy.orders, queue=one_off((head, *rest), 0)))
    return replace(economy, days={**economy.days, PLAYER: replace(day, tap=to)})


def _left(town: Town) -> Economy:
    """An entry whose card or mix is gone for good leaves from anywhere, and a mix that controls once it is done. What an entry has done is
    taken off its times, and it leaves with the last.
    The hands are free as a round ends, so that a rule goes before the next."""
    economy, now = town.economy, running(town.economy)
    if not economy.orders.queue:
        return economy
    ended = now is not None and not left(town, now[1])
    counted_off = one_off(economy.orders.queue, now[0]) if ended and now else economy.orders.queue
    for n in reversed(range(len(counted_off))):
        counted_off = _stage_off(town, counted_off, n)
    queue = tuple(entry for entry in counted_off if not _gone(town, entry))
    unstarted = {PICKED_GONE + e.card: 1 for e in counted_off if isinstance(e, QueuedTap) and _gone(town, e) and _unstarted(town, e)}
    unstarted |= {MIX_GONE + e.mix: 1 for e in counted_off if isinstance(e, QueuedMix) and _gone(town, e)}
    while (head := controlling(_queued(town, queue))) and isinstance(head, QueuedMix) and is_there(town, head.until):
        n = queue.index(head)
        queue = (*queue[:n], *queue[n + 1:])
    free = untapped(economy) if now and (ended or _gone(town, now[1])) else economy
    free = to_the_rules(free) if step_over(economy.orders.queue, queue) else free
    return given_back(replace(town, economy=replace(free, orders=replace(economy.orders, queue=queue), tallies={**free.tallies, **unstarted})), economy.orders.queue)


def _unstarted(town: Town, entry: Queued) -> bool:
    """An answer picked it and nothing of it was ever begun or paid for (SC81)."""
    if not isinstance(entry, QueuedTap) or not entry.answered or entry.began is not None:
        return False
    state = state_of(town.economy, entry.card)
    return not state.stage and not state.paid and not state.work


def _stage_off(town: Town, queue: tuple[Queued, ...], n: int) -> tuple[Queued, ...]:
    """The stage that this entry's step was in is over, so the step is. If the hands have left it before that, the entry waits as before."""
    entry = queue[n]
    if isinstance(entry, QueuedHours):
        claim = claim_of(town.economy, entry)
        ended = entry.to is not None and (claim is None or claim.work.start_value >= entry.to)
        return (*queue[:n], replace(entry, to=None), *queue[n + 1:]) if ended else queue
    if isinstance(entry, QueuedTap) and isinstance(town.plan.catalogue.cards[entry.card].doer, ByParty):
        return one_off(queue, n) if state_of(town.economy, entry.card).trip else queue
    if not isinstance(entry, QueuedTap) or entry.began is None:
        return queue
    if of_loads(town, entry):
        return queue if taken(town, town.plan.catalogue.cards[entry.card]) else one_off(queue, n)
    card, state = town.plan.catalogue.cards[entry.card], state_of(town.economy, entry.card)
    if state.stage > entry.began:
        return one_off(queue, n, state.stage - entry.began)
    off = takes_hands(card, town.facts) and town.economy.days.get(PLAYER, Day(None)).tap != card.id and (started_once(card) or not state.tapped)
    return (*queue[:n], replace(entry, began=None), *queue[n + 1:]) if off else queue


def _bar_full(town: Town) -> Economy:
    """The hands are free as a rule's run of a line is done, so that the rules are read again."""
    now = bar_now(town.economy)
    if now is None or left(town, now) and not _gone(town, now):
        return town.economy
    economy = barless(town.economy, now.card)
    return economy if left(town, now) else credit(economy, now.card)


def _queued(town: Town, queue: tuple[Queued, ...]) -> Town:
    return replace(town, economy=replace(town.economy, orders=replace(town.economy.orders, queue=queue)))


def _gone(town: Town, entry: Queued) -> bool:
    """A mix is gone once none of its jobs can ever be done again (991)."""
    if isinstance(entry, QueuedMix):
        jobs = mix_jobs(town, entry.mix)
        return bool(jobs) and all(over(town, job.id) for job in jobs)
    if isinstance(entry, QueuedHours):
        return claim_of(town.economy, entry) is None
    if isinstance(entry, QueuedTap):
        return over(town, entry.card)
    return _never_again(town, entry.card)


def over(town: Town, card: CardId) -> bool:
    """Finished, or never to be done again."""
    return finished(state_of(town.economy, card), town.plan.catalogue.cards[card]) or _never_again(town, card)


def _never_again(town: Town, card: CardId) -> bool:
    """Retired, or its `when` is shut for good, as by a later stretch's `closes` (EN34). Whoever is out on a closed one finishes it."""
    if retired(town, card):
        return True
    state = state_of(town.economy, card)
    return not under_way(state) and not state.trip and _shut(town.plan.catalogue.cards[card].when, town.facts)


def _shut(when: Condition, facts: Facts) -> bool:
    """It doesn't hold and never will again: something that it rules out holds for good. One that only doesn't hold yet is not."""
    if isinstance(when, Join):
        return (any if when.every else all)(_shut(part, facts) for part in when.parts)
    return isinstance(when, Not) and _lasts(when.part, facts)


def _lasts(when: Condition, facts: Facts) -> bool:
    """It holds by what has been seen or done, which stays so. A season or a state can turn back, so a close by one only shuts for now."""
    if isinstance(when, Join):
        return (all if when.every else any)(_lasts(part, facts) for part in when.parts)
    return isinstance(when, Atom) and when.fact in (Fact.SEEN, Fact.DONE) and when.op is Op.TRUE and facts.holds(when)


def _next(town: Town) -> Economy:
    """The entry that controls is tapped if only a tap holds it back. It waits while a rule's mix runs, unless it is the opening's
    and its bar was begun and left, and for hands if it needs them."""
    head = controlling(town)
    if head is None or isinstance(head, QueuedMix) or going(town.economy):
        return town.economy
    if isinstance(head, QueuedHours):
        return _next_step(town, head)
    card, day = town.plan.catalogue.cards[head.card], town.economy.days.get(PLAYER, Day(None))
    now = _without_own(town, before_next(town, day))
    left_off = card.stretch == OPENING and (lent(town, card) if isinstance(head, QueuedTap) else rest_of(town.economy, card.id).done > 0)
    if now.mix is not None and not left_off or now.card is not None and not card.passes or away(town, card):
        return town.economy
    if isinstance(head, QueuedRun):
        return tapped(town, card.id) if can_begin(town, card.id) else town.economy
    return tap_it(begin(town, head), card.id) if tappable(town, card) else town.economy


def _next_step(town: Town, head: QueuedHours) -> Economy:
    """The next step of an answer's hours begins once the player is back or up, with their hands free."""
    now = _without_own(town, before_next(town, town.economy.days.get(PLAYER, Day(None))))
    return town.economy if now.mix is not None or now.card is not None or gone(town) else next_step(town, head)


def _laid_next(town: Town) -> Economy:
    """The first load in Next that can be laid is, whatever is above it in the list and wherever the hands are: the player's may be out (948). So
    is a job that only takes something started, while a tap could; one that was started otherwise is its entry's (1101)."""
    queue = town.economy.orders.queue
    for entry in queue:
        if not isinstance(entry, QueuedTap) or not beside(town, entry):
            continue
        card = town.plan.catalogue.cards[entry.card]
        if not by_load(card) and state_of(town.economy, card.id).tapped and entry.began is None:
            return begin(town, entry).economy
        if town.cant_start(town, entry):
            continue
        if not by_load(card) and tappable(town, card) and not keeps_from_next(town, card):
            return tap_it(begin(town, entry), card.id)
        if can_lay(town, card):
            return _laid(town, card)
    return town.economy


def _laid(town: Town, card: Card) -> Economy:
    """A load that an entry of Next or a rule asks for. It is the entry's when both do, and its count goes down (951)."""
    economy = laid(town, card)
    queue = economy.orders.queue
    n = next((n for n, entry in enumerate(queue) if isinstance(entry, QueuedTap) and entry.card == card.id), None)
    if n is None:
        return economy
    return replace(economy, orders=replace(economy.orders, queue=(*queue[:n], replace(queue[n], began=0), *queue[n + 1:])))


def moving_turns(town: Town, table: Table) -> Iterable[int | None]:
    return rule_lines.moving_turns(town, table, queued_share(town))


def marks(town: Town) -> list[tuple[StoreId, int]]:
    """What a store crosses as a rule comes on or lets go, or an entry is done or can begin, as measures.Turn."""
    return [*rule_lines.turns(town), *done_turns(town), *begin_turns(town), *start_turns(town), *lay_turns(town), *helps.turns(town)]


def called(town: Town) -> Economy:
    """The first card that a rule asks for and only a tap holds back is tapped, or its line is run once. One that needs hands waits for a tap that has them, and
    for a rule before its own that has."""
    day = town.economy.days.get(PLAYER, Day(None))
    for n, rule in enumerate(day.rules):
        if not isinstance(rule, TapRule) or not rule_holds(town, day, n):
            continue
        card = town.plan.catalogue.cards[rule.card]
        if can_lay(town, card):
            return _laid(town, card)
        if by_load(card) or away(town, card):
            continue
        if card.standing and not runs_by_tap(card) and not retired(town, card.id) and left(town, QueuedRun(card.id)) > 0 and can_begin(town, card.id) and _free(town, day, n):
            return tapped(town, card.id, ruled=True)
        if tappable(town, card) and (card.passes or only_takes(card, town.facts) or _free(town, day, n)):
            return tap_it(town, card.id)
    return town.economy


def _free(town: Town, day: Day, n: int) -> bool:
    if going(town.economy) or n in day.under and next_takes(town):
        return False
    now = _without_own(town, only(day, range(n)))
    return now.mix is None and now.card is None


def _without_own(town: Town, day: Day) -> Runs:
    """What the tap in progress and the rules of that day come to, without the queue and the player's own mix."""
    economy = town.economy
    bare = replace(economy, orders=replace(economy.orders, queue=()), days={**economy.days, PLAYER: replace(day, active=None)})
    return runs(replace(town, economy=bare), PLAYER)
