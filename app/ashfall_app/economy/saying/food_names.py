"""The `game:` names of the food: what is in the pot, what the cellar's sacks have given, and what is in the cold store."""
from collections.abc import Callable, Mapping
from fractions import Fraction

from ...engine.core.units import QUANTITY_SCALE
from ..limits.pools import POOLED
from ..stores import MEALS, MEAT, amount_in
from .asked import TownAsked

HOARD = "iii-7/r_hoard_draw"
FOOD: Mapping[str, Callable[[TownAsked], Fraction]] = {
    "pot_portions": lambda town: Fraction(amount_in(town.at.town.economy, MEALS) // QUANTITY_SCALE),
    "hoard_drawn": lambda town: Fraction(town.at.town.economy.tallies.get(POOLED + HOARD, 0), QUANTITY_SCALE),
    "meat_sides_before": lambda town: Fraction(amount_in(town.at.town.economy, MEAT) // QUANTITY_SCALE),
}
"""`meat_sides_before` is said by the scene that takes half of it, which fills its words before it takes (story/scenes.py)."""
