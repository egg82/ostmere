"""A rule or the head of the queue that taps a card, in the opening alone (rulings 462 and 463)."""
from dataclasses import replace

from ...design.cards import Card
from ...design.ids import PLAYER
from ...engine.core.ids import CardId
from ..cards import Wait, started, state_of, waits
from ..stages import finished, under_way
from ..state import Day, Economy, Queued, QueuedTap, TapRule
from ..stores import Town, amount_in
from .by_share import can_share, lent
from .mixes import Runs, retired_in, runs


def begins(town: Town) -> Economy:
    """What is done leaves the queue, every stage that can start does, and once none can, a rule taps, or else the head of the queue."""
    for step in (_left, _handed, started, called, _next):
        if (economy := step(town)) != town.economy:
            return economy
    return town.economy


def _handed(town: Town) -> Economy:
    """A bar that a share began has all of the hands once its card is tapped."""
    economy, day = town.economy, town.economy.days.get(PLAYER, Day(None))
    for card, state in economy.cards.items():
        if day.tap is None and state.tapped and can_share(town.plan.catalogue.cards[card]) and under_way(state):
            return replace(economy, days={**economy.days, PLAYER: replace(day, tap=card)})
    return economy


def _tappable(town: Town, card: Card) -> bool:
    return waits(town, card) == (Wait.TAP,) or lent(state_of(town.economy, card.id), card)


def _left(town: Town) -> Economy:
    """An entry whose card or mix is gone for good leaves from anywhere, and the head once it is done."""
    if not town.economy.orders.queue:
        return town.economy
    queue = tuple(entry for entry in town.economy.orders.queue if not _gone(town, entry))
    while queue and _done(town, queue[0]):
        queue = queue[1:]
    return replace(town.economy, orders=replace(town.economy.orders, queue=queue))


def _gone(town: Town, entry: Queued) -> bool:
    if isinstance(entry, QueuedTap):
        return finished(state_of(town.economy, entry.card), town.plan.catalogue.cards[entry.card])
    return bool(retired_in(town, entry.mix))


def _done(town: Town, entry: Queued) -> bool:
    if isinstance(entry, QueuedTap):
        return state_of(town.economy, entry.card).stage >= entry.until
    return amount_in(town.economy, entry.store) >= entry.level


def _next(town: Town) -> Economy:
    """The head of the queue is tapped if only a tap holds it back. It waits while a rule's mix runs, and for hands if it needs them."""
    head = next(iter(town.economy.orders.queue), None)
    if not isinstance(head, QueuedTap):
        return town.economy
    card, day = town.plan.catalogue.cards[head.card], town.economy.days.get(PLAYER, Day(None))
    now = _without_own(town, day)
    ready = _tappable(town, card) and now.mix is None and (card.passes or now.card is None)
    return _tapped(town, card.id) if ready else town.economy


def called(town: Town) -> Economy:
    """The first card that a rule asks for and only a tap holds back is tapped. One that needs hands waits for a tap that has them, and
    for a rule before its own that has."""
    day = town.economy.days.get(PLAYER, Day(None))
    for n, rule in enumerate(day.rules):
        if not isinstance(rule, TapRule) or n not in day.on:
            continue
        card = town.plan.catalogue.cards[rule.card]
        if _tappable(town, card) and (card.passes or _free(town, day, n)):
            return _tapped(town, card.id)
    return town.economy


def _free(town: Town, day: Day, n: int) -> bool:
    now = _without_own(town, replace(day, rules=day.rules[:n], on=tuple(i for i in day.on if i < n)))
    return now.mix is None and now.card is None


def _without_own(town: Town, day: Day) -> Runs:
    """What the tap in progress and the rules of that day come to, without the queue and the player's own mix."""
    economy = town.economy
    bare = replace(economy, orders=replace(economy.orders, queue=()), days={**economy.days, PLAYER: replace(day, active=None)})
    return runs(replace(town, economy=bare), PLAYER)


def _tapped(town: Town, card: CardId) -> Economy:
    return replace(town.economy, cards={**town.economy.cards, card: replace(state_of(town.economy, card), tapped=True)})
