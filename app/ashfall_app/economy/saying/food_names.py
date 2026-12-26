"""The `game:` names of the food: what is in the pot and what its cards make in a day, what the cellar's sacks have given, and what is in
the cold store."""
from collections.abc import Callable, Mapping
from fractions import Fraction

from ...design.saying.sums import NoNumber
from ...engine.core.ids import CardId
from ...engine.core.units import QUANTITY_SCALE
from ..limits.pools import POOLED
from ..stores import MEALS, MEAT, amount_in
from .asked import TownAsked

def _pot_meals_day(town: TownAsked) -> Fraction:
    """Of the plain pot and the cards that take its place."""
    pot = town.catalogue.cards[POT]
    assert pot.standing is not None
    by = town.at.day(MEALS).by
    if not (made := sum((by.get(card, Fraction(0)) for card in (POT, *(case.value for case in pot.standing.share_to))), Fraction(0))):
        raise NoNumber("nothing is cooked")
    return made


POT, HOARD = CardId("cook_pot"), "iii-7/r_hoard_draw"
FOOD: Mapping[str, Callable[[TownAsked], Fraction]] = {
    "pot_portions": lambda town: Fraction(amount_in(town.at.town.economy, MEALS) // QUANTITY_SCALE),
    "pot_meals_day": _pot_meals_day,
    "hoard_drawn": lambda town: Fraction(town.at.town.economy.tallies.get(POOLED + HOARD, 0), QUANTITY_SCALE),
    "meat_sides_before": lambda town: Fraction(amount_in(town.at.town.economy, MEAT) // QUANTITY_SCALE),
}
"""`meat_sides_before` is said by the scene that takes half of it, which fills its words before it takes (story/scenes.py)."""
