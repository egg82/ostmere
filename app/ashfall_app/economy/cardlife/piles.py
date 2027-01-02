"""What the pile of an open build still wants (format.md, "Cards")."""
from collections.abc import Mapping

from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..settling.once import once
from ..state import UNTOUCHED
from ..stores import Town
from .comes_round import puts_by


@once
def wanting(town: Town) -> Mapping[tuple[CardId, StoreId], int]:
    """What each open build's pile still wants of its next stage, in engine units."""
    out: dict[tuple[CardId, StoreId], int] = {}
    for card in (c for c in town.builds if puts_by(town.economy, town.plan.catalogue, c)):
        pile = town.economy.cards.get(card.id, UNTOUCHED).pile
        for store, n in town.takes(town, card, None).items():
            if (left := int(n * QUANTITY_SCALE) - pile.get(store, 0)) > 0:
                out[card.id, store] = left
    return out
