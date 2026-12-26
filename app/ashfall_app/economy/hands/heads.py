"""What keeps an entry of the queue from starting now. One that can't is passed over and keeps its place (mixes.controlling)."""
from collections.abc import Mapping

from ...design.cards import ByParty, Card
from ...design.ids import OPENING
from ...engine.core.ids import CardId, StoreId
from ..cards import WAITS, Wait, asks, goes_now, is_open, state_of
from ..limits.floors import floor
from ..food import is_food
from ..stages import between, under_way
from ..state import Queued, QueuedMix, QueuedRun, QueuedTap
from ..stores import Town
from .line_runs import can_begin, has_hands
from .mixes import retired_in

HANDS = frozenset((Wait.TAP, Wait.DAY))
"""The queue taps it, and comes to it when the hands are free. Whether a card needs a tap follows from what runs, which asks this."""


def cant_start(town: Town, entry: Queued) -> bool:
    """Something else than the hands holds it back now. A mix starts unless it has stopped (SC43), and one that is done or under way is no
    longer held back, but by a later stretch's card that has closed."""
    if isinstance(entry, QueuedMix):
        return bool(retired_in(town, entry.mix))
    if isinstance(entry, QueuedRun):
        return not has_hands(town.economy, entry.card) and not can_begin(town, entry.card)
    card, state = town.plan.catalogue.cards[entry.card], state_of(town.economy, entry.card)
    if state.stage >= entry.until or under_way(state) and (card.stretch == OPENING or is_open(town, card)):
        return False
    return not is_open(town, card) or any(holds(town, card) for why, holds in WAITS if why not in HANDS)


def tap_takes(town: Town, entry: QueuedTap) -> Mapping[StoreId, int]:
    """What the stores must still hold for its next stage, less what is in its pile. Nothing for one that is under way."""
    card = town.plan.catalogue.cards[entry.card]
    return {} if under_way(state_of(town.economy, card.id)) else _lacks(town, card)


def fed_lacks(town: Town) -> dict[tuple[CardId, StoreId], int]:
    """What a party that has yet to leave still lacks in the stores, food and all. The piles hold the price alone."""
    out: dict[tuple[CardId, StoreId], int] = {}
    for ident, effects in town.plan.with_card.items():
        if ident in town.at_hand and (card := town.plan.catalogue.cards.get(ident)) and isinstance(card.doer, ByParty):
            state = state_of(town.economy, ident)
            if state.trip is None and between(state, card) and any(is_food(card, e) for e in effects) and is_open(town, card):
                out |= {(ident, store): left for store, left in _lacks(town, card).items()}
    return out


def _lacks(town: Town, card: Card) -> dict[StoreId, int]:
    state = state_of(town.economy, card.id)
    return {store: left for store, n in asks(town, card, goes_now(town, card)).items() if (left := n - state.pile.get(store, 0)) > 0}


def tap_turns(town: Town) -> list[tuple[StoreId, int]]:
    """What each store crosses as a tap in the queue can start, or no longer can, as measures.Turn."""
    return [(store, n + floor(town, store)) for entry in town.economy.orders.queue if isinstance(entry, QueuedTap)
            for store, n in tap_takes(town, entry).items()]
