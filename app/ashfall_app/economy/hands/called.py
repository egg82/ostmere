"""A rule or the head of the queue that taps a card (rulings 462 and 463)."""
from collections.abc import Iterable
from dataclasses import replace

from ...design.cards import Card
from ...design.ids import OPENING, PLAYER
from ...engine.core.ids import CardId, StoreId
from ..cardlife.aside import set_aside
from ..cardlife.run_in import one_more
from ..cards import Wait, all_day, is_open, started, state_of, waits
from ..limits import rule_lines
from ..settling.finishing import finishing
from ..settling.notch import stepped
from ..shares import Table
from ..stages import finished, runs_by_tap, started_once, takes_hands, under_way
from ..state import Day, Economy, Queued, QueuedMix, QueuedRun, QueuedTap, TapRule
from ..stores import Town
from .by_share import lent
from .cut_in import begin, hands_on
from .days import one_off, only
from .heads import tap_turns
from .line_runs import (bar_now, barless, begin_turns, can_begin, counted as counted, full_at as full_at, left, let_go, rest_of,
                        running, tapped, untapped)
from .mixes import Runs, before_next, controlling, queued_mix, retired, rule_holds, runs, shares_now, shares_of
from .pace import paced
from .people import in_town
from .until import done_turns, is_there, queued_share


def begins(town: Town) -> Economy:
    """What is done leaves the queue, every stage that can start does, and once none can, a rule taps, or else the queue."""
    for step in (paced, stepped, _left, _handed_back, _bar_full, let_go, _handed, _finishing, set_aside, started, called, _next):
        if (economy := step(town)) != town.economy:
            return economy
    return town.economy


def _finishing(town: Town) -> Economy:
    return finishing(town, called)


def _handed(town: Town) -> Economy:
    """A card that has the player's whole day has the hands. Else a bar that a share began, or that was cut in on, has all of them once its
    card is tapped."""
    economy, day = town.economy, town.economy.days.get(PLAYER, Day(None))
    if (taken := all_day(town)) and day.tap != taken[0]:
        return _given_up(economy, day, taken[0])
    for card, state in economy.cards.items():
        job = town.plan.catalogue.cards[card]
        if day.tap is None and state.tapped and not started_once(job) and takes_hands(job, town.facts) and under_way(state):
            return replace(economy, days={**economy.days, PLAYER: replace(day, tap=card)})
    return economy


def _given_up(economy: Economy, day: Day, to: CardId) -> Economy:
    """A run in front that the hands leave with nothing done of it has one time less."""
    head, *rest = economy.orders.queue or (None,)
    if isinstance(head, QueuedRun) and head.card == day.tap and not head.done:
        economy = replace(economy, orders=replace(economy.orders, queue=one_off((head, *rest), 0)))
    return replace(economy, days={**economy.days, PLAYER: replace(day, tap=to)})


def _tappable(town: Town, card: Card) -> bool:
    return waits(town, card) == (Wait.TAP,) or lent(town, card) and (card.stretch == OPENING or is_open(town, card))


def _away(town: Town, card: Card) -> bool:
    """Nothing of a later stretch is begun or paid for by an entry or a rule while the player is out: a tap isn't taken then either."""
    return card.stretch != OPENING and not card.passes and PLAYER not in in_town(town)


def _left(town: Town) -> Economy:
    """An entry whose card or mix is gone for good leaves from anywhere, and a mix that controls once it is done. What an entry has done is
    taken off its times, and it leaves with the last.
    The hands are free as a round ends, so that a rule goes before the next."""
    economy, now = town.economy, running(town.economy)
    if not economy.orders.queue:
        return economy
    ended = now is not None and not left(town, now[1])
    if ended and now and now[1].of:
        economy = one_more(economy, town.plan.catalogue.cards[now[1].card])
    counted_off = one_off(economy.orders.queue, now[0]) if ended and now else economy.orders.queue
    for n in reversed(range(len(counted_off))):
        counted_off = _stage_off(town, counted_off, n)
    queue = tuple(entry for entry in counted_off if not _gone(town, entry))
    while (head := controlling(_queued(town, queue))) and isinstance(head, QueuedMix) and is_there(town, head.until):
        n = queue.index(head)
        queue = (*queue[:n], *queue[n + 1:])
    free = untapped(economy) if now and (ended or _gone(town, now[1])) else economy
    return replace(free, orders=replace(economy.orders, queue=queue))


def _stage_off(town: Town, queue: tuple[Queued, ...], n: int) -> tuple[Queued, ...]:
    """The stage that this entry's step was in is over, so the step is. If the hands have left it before that, the entry waits as before."""
    entry = queue[n]
    if not isinstance(entry, QueuedTap) or entry.began is None:
        return queue
    card, state = town.plan.catalogue.cards[entry.card], state_of(town.economy, entry.card)
    if state.stage > entry.began:
        return one_off(queue, n, state.stage - entry.began)
    off = takes_hands(card, town.facts) and town.economy.days.get(PLAYER, Day(None)).tap != card.id and (started_once(card) or not state.tapped)
    return (*queue[:n], replace(entry, began=None), *queue[n + 1:]) if off else queue


def _bar_full(town: Town) -> Economy:
    """The hands are free as a rule's run of a line is done, so that the rules are read again."""
    now = bar_now(town.economy)
    return town.economy if now is None or left(town, now) and not _gone(town, now) else barless(town.economy, now.card)


def _handed_back(town: Town) -> Economy:
    """The queue's mix leaves once a card that has a share in it, and that what would run without the queue hasn't, has run out of what it takes."""
    economy, now = town.economy, runs(town, PLAYER)
    head = queued_mix(town)
    if head is None or now.mix != head.mix:
        return economy
    own = shares_now(_queued(town, ()), PLAYER)
    dry = {pause.runner for pause in economy.pauses}
    if not any(share > 0 and card in dry and card not in own for card, share in shares_of(town, head.mix).items()):
        return economy
    n = economy.orders.queue.index(head)
    return replace(economy, orders=replace(economy.orders, queue=(*economy.orders.queue[:n], *economy.orders.queue[n + 1:])))


def _queued(town: Town, queue: tuple[Queued, ...]) -> Town:
    return replace(town, economy=replace(town.economy, orders=replace(town.economy.orders, queue=queue)))


def _gone(town: Town, entry: Queued) -> bool:
    if isinstance(entry, QueuedTap):
        return finished(state_of(town.economy, entry.card), town.plan.catalogue.cards[entry.card])
    return isinstance(entry, QueuedRun) and retired(town, entry.card)


def _next(town: Town) -> Economy:
    """The entry that controls is tapped if only a tap holds it back. It waits while a rule's mix runs, unless it is the opening's
    and its bar was begun and left, and for hands if it needs them."""
    head = controlling(town)
    if head is None or isinstance(head, QueuedMix):
        return town.economy
    card, day = town.plan.catalogue.cards[head.card], town.economy.days.get(PLAYER, Day(None))
    now = _without_own(town, before_next(town, day))
    left_off = card.stretch == OPENING and (lent(town, card) if isinstance(head, QueuedTap) else rest_of(town.economy, card.id).done > 0)
    if now.mix is not None and not left_off or now.card is not None and not card.passes or _away(town, card):
        return town.economy
    if isinstance(head, QueuedRun):
        return tapped(town, card.id) if can_begin(town, card.id) else town.economy
    return _tapped(begin(town, head), card.id) if _tappable(town, card) else town.economy


def moving_turns(town: Town, table: Table) -> Iterable[int | None]:
    return rule_lines.moving_turns(town, table, queued_share(town))


def marks(town: Town) -> list[tuple[StoreId, int]]:
    """What a store crosses as a rule comes on or lets go, or an entry is done or can begin, as measures.Turn."""
    return [*rule_lines.turns(town), *done_turns(town), *begin_turns(town), *tap_turns(town)]


def called(town: Town) -> Economy:
    """The first card that a rule asks for and only a tap holds back is tapped, or its line is run once. One that needs hands waits for a tap that has them, and
    for a rule before its own that has."""
    day = town.economy.days.get(PLAYER, Day(None))
    for n, rule in enumerate(day.rules):
        if not isinstance(rule, TapRule) or not rule_holds(town, day, n):
            continue
        card = town.plan.catalogue.cards[rule.card]
        if _away(town, card):
            continue
        if card.standing and not runs_by_tap(card) and not retired(town, card.id) and left(town, QueuedRun(card.id)) > 0 and can_begin(town, card.id) and _free(town, day, n):
            return tapped(town, card.id, ruled=True)
        if _tappable(town, card) and (card.passes or _free(town, day, n)):
            return _tapped(town, card.id)
    return town.economy


def _free(town: Town, day: Day, n: int) -> bool:
    now = _without_own(town, only(day, range(n)))
    return now.mix is None and now.card is None


def _without_own(town: Town, day: Day) -> Runs:
    """What the tap in progress and the rules of that day come to, without the queue and the player's own mix."""
    economy = town.economy
    bare = replace(economy, orders=replace(economy.orders, queue=()), days={**economy.days, PLAYER: replace(day, active=None)})
    return runs(replace(town, economy=bare), PLAYER)


def _tapped(town: Town, card: CardId) -> Economy:
    there = replace(town.economy, cards={**town.economy.cards, card: replace(state_of(town.economy, card), tapped=True)})
    return hands_on(replace(town, economy=there), town.plan.catalogue.cards[card])
