"""The pot run dry (GA10, EN56, ruling 575): from when the meals store is empty, with nothing behind it, until it has a meal for
each who eats from it, or is full. It is a tally of the state's own name, so how long it has held is in the save."""
from dataclasses import replace

from ...design.cards import Card
from ...design.ids import PlaceId, StateId
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..state import Economy
from ..stores import MEALS, POT_STANDS, Town, amount_in, cap, is_out, mouths, put

NO_MEAL = StateId("no_meal")
GOT_FOR_IT = frozenset(StoreId(s) for s in ("roots", "meat", "meals"))
"""A card of the town's whose first thing made is one of these gets food in (format.md, "Standing cards")."""


def dry(town: Town) -> bool:
    if not town.facts.holds(POT_STANDS):
        return False
    return is_out(town, MEALS) or NO_MEAL in town.economy.tallies and amount_in(town.economy, MEALS) < min(_a_meal_each(town), cap(town, MEALS))


def stocked(town: Town) -> Economy:
    """The economy as it stands once the pot has its meal for each again, for the rates it will have then."""
    economy = town.economy
    meals = put(min(_a_meal_each(town), cap(town, MEALS)), economy.time)
    return replace(economy, stores={**economy.stores, MEALS: meals},
                   tallies={name: since for name, since in economy.tallies.items() if name != NO_MEAL})


def gets(card: Card) -> StoreId | None:
    """The store that a card of the town's gets food into, None for one that doesn't."""
    made = card.standing.makes[0][0] if card.standing and card.standing.makes else None
    return made if card.place == PlaceId("town") and made in GOT_FOR_IT else None


def _a_meal_each(town: Town) -> int:
    return mouths(town) * QUANTITY_SCALE


def turns(town: Town) -> tuple[tuple[StoreId, int], ...]:
    """As measures.Turn. A full store is an event already."""
    return ((MEALS, _a_meal_each(town)),)
