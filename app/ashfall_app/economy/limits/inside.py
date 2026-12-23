"""What of a store is in one place, where a scene takes from that part alone."""
import math
from collections.abc import Mapping
from fractions import Fraction

from ...design.effects import Do, Flow, On, PlaceTarget
from ...design.ids import PlaceId
from ...engine.core.ids import StoreId
from ..stores import MEALS, Town, acts, amount_in

LARDER_MEALS = StoreId("game:larder_meals")
PARTS: Mapping[StoreId, tuple[StoreId, PlaceId]] = {LARDER_MEALS: (MEALS, PlaceId("game:larder"))}
"""Each part by its name in the sheets: the store it is a part of, and where it is. The sheets have no field for that."""


def inside(town: Town, part: StoreId) -> int | None:
    """In engine units, by the share of it that a raid on the place could reach. None while nothing says what is there."""
    store, place = PARTS[part]
    shares = [e.amount for e in town.plan.catalogue.effects.values() if e.on is On.CAP and e.op is Do.SET and Flow.RAIDS in e.reaches
              and PlaceTarget(place) in e.within and isinstance(e.amount, Fraction) and acts(town, e)]
    return math.floor(amount_in(town.economy, store) * max(shares)) if shares else None
