"""What keeps an entry of the queue from starting now. One that can't is passed over and keeps its place (mixes.controlling)."""
from collections.abc import Mapping

from ...engine.core.ids import StoreId
from ..cards import WAITS, Wait, asks, goes_now, is_open, state_of
from ..limits.floors import floor
from ..stages import under_way
from ..state import Queued, QueuedMix, QueuedRun, QueuedTap
from ..stores import Town
from .line_runs import can_begin, has_hands

HANDS = frozenset((Wait.TAP, Wait.DAY))
"""The queue taps it, and comes to it when the hands are free. Whether a card needs a tap follows from what runs, which asks this."""


def cant_start(town: Town, entry: Queued) -> bool:
    """Something else than the hands holds it back now. A mix always starts, and one that is done or under way is no longer held back."""
    if isinstance(entry, QueuedMix):
        return False
    if isinstance(entry, QueuedRun):
        return not has_hands(town.economy, entry.card) and not can_begin(town, entry.card)
    card, state = town.plan.catalogue.cards[entry.card], state_of(town.economy, entry.card)
    if state.stage >= entry.until or under_way(state):
        return False
    return not is_open(town, card) or any(holds(town, card) for why, holds in WAITS if why not in HANDS)


def tap_takes(town: Town, entry: QueuedTap) -> Mapping[StoreId, int]:
    """What the stores must still hold for its next stage, less what is in its pile. Nothing for one that is under way."""
    card, state = town.plan.catalogue.cards[entry.card], state_of(town.economy, entry.card)
    if under_way(state):
        return {}
    return {store: left for store, n in asks(town, card, goes_now(town, card)).items() if (left := n - state.pile.get(store, 0)) > 0}


def tap_turns(town: Town) -> list[tuple[StoreId, int]]:
    """What each store crosses as a tap in the queue can start, or no longer can, as measures.Turn."""
    return [(store, n + floor(town, store)) for entry in town.economy.orders.queue if isinstance(entry, QueuedTap)
            for store, n in tap_takes(town, entry).items()]
