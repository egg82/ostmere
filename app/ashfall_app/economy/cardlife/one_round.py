"""What one round of a card takes and gives, for its row on Tasks (SC23): a stage of a job, or the bar of a line."""
from collections.abc import Mapping

from ...design.cards import Card
from ...design.scenes.landing import falls_due, last_stage
from ..cards import asks, goes_now, state_of
from ..changes import gain
from ..fires import comes_with
from ..limits.floors import spare
from ..hands.line_runs import makes_of, price_of, rest_of
from ..stages import under_way
from ..state import CardState
from ..stores import Town
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE


def takes(town: Town, card: Card) -> Mapping[StoreId, int]:
    """In engine units. Of a bar that is begun, what is left to take. Nothing for a job under way, which paid as it started, and for a line
    whose record has no work for a bar."""
    if card.standing:
        return {store: n for store, n in price_of(town, card.id).items() if n}
    return {} if under_way(state_of(town.economy, card.id)) else asks(town, card, goes_now(town, card))


def laid(town: Town, card: Card) -> Mapping[StoreId, int]:
    """What of that lies in the job's pile, so that the stores don't pay it again."""
    pile = state_of(town.economy, card.id).pile
    return {store: min(n, pile[store]) for store, n in takes(town, card).items() if pile.get(store)}


def towards(town: Town, state: CardState, store: StoreId) -> int | None:
    """What the pile and the store hold towards it. None: nobody has counted."""
    pile = state.pile.get(store, 0)
    return pile + spare(town, store) if pile or store in town.economy.stores else None


def makes(town: Town, card: Card) -> Mapping[StoreId, int]:
    """In engine units, before the room there is limits it: what is sure to come as the round ends, as things are now. What hangs on
    how it ends, or on who comes back, isn't in it."""
    if card.standing:
        return {store: n for store, n in makes_of(town, rest_of(town.economy, card.id)).items() if n}
    at = state_of(town.economy, card.id).stage + 1
    last = last_stage(card, at)
    out = dict(gain(town, tuple(e for e, stage in card.pays if falls_due(card, e, stage, at, last) and town.facts.holds(e.when))))
    for more in ({s: int(n * QUANTITY_SCALE) for s, n in card.brings.items()} if last else {}, comes_with(town, card)):
        for store, n in more.items():
            out[store] = out.get(store, 0) + n
    return {store: n for store, n in out.items() if n > 0}
