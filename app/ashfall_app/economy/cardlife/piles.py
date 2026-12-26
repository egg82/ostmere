"""What the pile of an open build still wants (format.md, "Cards")."""
from collections.abc import Mapping

from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..state import CardState
from ..stores import Town
from .comes_round import not_yet


def wanting(town: Town) -> Mapping[tuple[CardId, StoreId], int]:
    """What each open build's pile still wants of its next stage, in engine units."""
    out: dict[tuple[CardId, StoreId], int] = {}
    for card in (c for c in town.builds if not not_yet(town.economy, town.plan.catalogue, c)):
        pile = town.economy.cards.get(card.id, CardState()).pile
        for store, n in town.takes(town, card).items():
            if (left := int(n * QUANTITY_SCALE) - pile.get(store, 0)) > 0:
                out[card.id, store] = left
    return out
