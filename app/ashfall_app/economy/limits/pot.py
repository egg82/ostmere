"""The pot run dry (GA10, EN56, ruling 575): from when the meals store is empty, with nothing behind it, until it has a meal for
each who eats from it, or is full. It is a tally of the state's own name, so how long it has held is in the save."""
from ...design.ids import StateId
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..stores import MEALS, POT_STANDS, Town, amount_in, cap, is_out, mouths

NO_MEAL = StateId("no_meal")


def dry(town: Town) -> bool:
    if not town.facts.holds(POT_STANDS):
        return False
    return is_out(town, MEALS) or NO_MEAL in town.economy.tallies and amount_in(town.economy, MEALS) < min(_a_meal_each(town), cap(town, MEALS))


def _a_meal_each(town: Town) -> int:
    return mouths(town) * QUANTITY_SCALE


def turns(town: Town) -> tuple[tuple[StoreId, int], ...]:
    """As measures.Turn. A full store is an event already."""
    return ((MEALS, _a_meal_each(town)),)
