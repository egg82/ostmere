"""The places on the road's list, and what a raid finds at each (EN140, EN141)."""
from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction

from ...design.effects import Effect, PlaceTarget, StoreTarget
from ...design.ids import PlaceId, StateId
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..limits.raiders import LARDER, LINE, is_cart_room, is_cart_share, is_most, is_worth
from ..shares import NONE
from ..stores import Town, acts
from .raids import in_reach


@dataclass(frozen=True)
class Leg:
    """Somewhere on the road's list that a raid can go. The larder is on it from the start."""

    place: PlaceId
    within: PlaceTarget
    store: StoreId
    guard: StateId | None


LEGS = (Leg(PlaceId("food"), LINE, StoreId("meals"), StateId("guard_food")), Leg(PlaceId("wood"), LINE, StoreId("charwood"), StateId("guard_wood")),
        Leg(PlaceId("larder"), LARDER, StoreId("meals"), None))
"""In the list's order. The names are `raid_took`'s values."""


def set_to(town: Town, of: Callable[[Effect], bool], leg: Leg | None) -> Fraction:
    """The largest that a rate of the kind sets, for one place on the list or for the whole road."""
    return max([r.amount for r in town.plan.raiding if of(r) and isinstance(r.amount, Fraction)
                and (r.within == () if leg is None else r.within == (leg.within,) and (r.unit == "fraction" or StoreTarget(leg.store) in r.reaches))
                and acts(town, r)], default=NONE)


def worth(town: Town, leg: Leg) -> Fraction:
    """To raiders: the place's own, times the loads of a full raid that are there (EN140)."""
    return set_to(town, is_worth, leg) * min(set_to(town, is_most, None), there(town, leg))


def there(town: Town, leg: Leg) -> int:
    """The whole loads that raiders can reach there. A load of food is one meal (EN141). On the line that is a part of what is on the
    cart they stop, and all of it until the sheets say which carts run."""
    if leg.within == LARDER:
        return int(in_reach(town, leg.store) * (set_to(town, is_most, leg) or 1)) // QUANTITY_SCALE
    return int(_on_a_cart(town, leg) * (set_to(town, is_cart_share, None) or 1)) // QUANTITY_SCALE


def _on_a_cart(town: Town, leg: Leg) -> int:
    """It leaves when it is full, or with all that its store had (EN160)."""
    stock, holds = in_reach(town, leg.store), set_to(town, is_cart_room, None)
    return min(stock, int(holds * QUANTITY_SCALE)) if holds else stock
