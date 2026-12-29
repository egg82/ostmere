"""The places on the road's list, and what a raid finds at each (EN140, EN141)."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ...design.effects import Effect, PlaceTarget, StoreTarget
from ...design.ids import PlaceId, StateId
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..limits.raiders import LARDER, LINE, YARD, is_cart_room, is_cart_share, is_fuel_cart, is_more, is_most, is_worn, is_worth
from ..shares import NONE
from ..state import GAP, Economy
from ..stores import Town, acts
from .post import POST
from .raids import in_reach


@dataclass(frozen=True)
class Leg:
    """Somewhere on the road's list that a raid can go. The larder is on it from the start."""

    place: PlaceId
    within: PlaceTarget
    stores: tuple[StoreId, ...]
    """What raiders take there, the first until it is out. The place's worth is told by the first."""
    guard: StateId | None


LEGS = (Leg(PlaceId("food"), LINE, (StoreId("meals"),), StateId("guard_food")), Leg(PlaceId("wood"), LINE, (StoreId("charwood"),), StateId("guard_wood")),
        Leg(PlaceId("larder"), LARDER, (StoreId("meals"),), None), Leg(GAP, YARD, (StoreId("charcoal"), StoreId("charwood")), None))
"""In the list's order. The names are those of RaidState.untold."""
FOOD = LEGS[0]
WORN = "worn:"
"""A tally by rate: the turns of the season that found it acting."""


def set_to(town: Town, of: Callable[[Effect], bool], leg: Leg | None) -> Fraction:
    """The largest that a rate of the kind sets, for one place on the list or for the whole road."""
    return max([r.amount for r in town.plan.raiding if of(r) and isinstance(r.amount, Fraction)
                and (r.within == () if leg is None else r.within == (leg.within,) and (r.unit == "fraction" or StoreTarget(leg.stores[0]) in r.reaches))
                and acts(town, r)], default=NONE)


def most(town: Town, leg: Leg) -> Fraction:
    """The loads a raid there takes at most: the road's, and what rates add on that stretch of it."""
    more = (r.amount for r in town.plan.raiding if is_more(r) and isinstance(r.amount, Fraction) and r.within == (leg.within,) and acts(town, r))
    return set_to(town, is_most, None) + sum(more, NONE)


def worth(town: Town, leg: Leg) -> Fraction:
    """To raiders: the place's own, times the loads of a full raid that are there (EN140). The seasons never bring it below
    nothing. A cart of fuel is weighed as a full raid's worth, whatever meals are in store (EN160), and as nothing where none is out."""
    by_season = sum((r.amount * town.economy.tallies.get(WORN + r.id, 0) for r in town.plan.raiding
                     if is_worn(r) and isinstance(r.amount, Fraction) and r.within == (leg.within,) and acts(town, r)), NONE)
    if leg == FOOD and (cart := fuel(town)):
        there = most(town, leg) if any(cart.values()) else NONE
    else:
        there = sum(full(town, leg).values())
    return max(NONE, set_to(town, is_worth, leg) + by_season) * there


def fuel(town: Town) -> Mapping[StoreId, int]:
    """While the post is sent fuel, the cart going out carries that and no food (EN160). It is none of the town's. What a raid gets is one
    load, or what is on the road if that is less: none, where no cart is out."""
    for rate in town.plan.raiding:
        if is_fuel_cart(rate) and acts(town, rate):
            assert isinstance(rate.amount, Fraction)
            aboard = sum(load.amount for load in town.economy.loads if load.place == POST)
            return {t.store: min(int(-rate.amount * QUANTITY_SCALE), aboard) for t in rate.reaches if isinstance(t, StoreTarget)}
    return {}


def full(town: Town, leg: Leg) -> Mapping[StoreId, int]:
    """The loads that one raid gets away with there if nothing stops it."""
    left, out = int(most(town, leg)), dict[StoreId, int]()
    for store in leg.stores:
        if n := min(left, _there(town, leg, store)):
            out[store], left = n, left - n
    return out


def worn(town: Town) -> Economy:
    """The season turns, for the worths that go by the seasons."""
    tallies = dict(town.economy.tallies)
    for rate in town.plan.raiding:
        if is_worn(rate) and acts(town, rate):
            tallies[WORN + rate.id] = tallies.get(WORN + rate.id, 0) + 1
    return replace(town.economy, tallies=tallies)


def _there(town: Town, leg: Leg, store: StoreId) -> int:
    """The whole loads that raiders can reach there. A load of food is one meal (EN141). On the line that is a part of what is on the
    cart they stop, and all of it until the sheets say which carts run."""
    if leg.within == LINE:
        return int(_on_a_cart(town, store) * (set_to(town, is_cart_share, None) or 1)) // QUANTITY_SCALE
    return int(in_reach(town, store) * (set_to(town, is_most, leg) or 1)) // QUANTITY_SCALE


def _on_a_cart(town: Town, store: StoreId) -> int:
    """It leaves when it is full, or with all that its store had (EN160)."""
    stock, holds = in_reach(town, store), set_to(town, is_cart_room, None)
    return min(stock, int(holds * QUANTITY_SCALE)) if holds else stock
