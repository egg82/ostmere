"""Which kind of rate an effect is, by its own words alone. plan.py sorts a catalogue's by these."""
from collections.abc import Iterable

from ...design.effects import CardTarget, Do, Effect, On, Per, PlaceTarget, StoreTarget
from ...engine.core.ids import StoreId
from ..hands.hours import HAND_HOURS
from .later import town_stores

NO_STORE = {HAND_HOURS, StoreId("loads"), StoreId("carry_loads"), StoreId("cart_days")}
"""What a rate names like a store and is hours owed, or room on a cart. Claims (hands/claims.py) and item S1 bring those."""


def fires(effect: Effect) -> bool:
    """It is `once`, or `each` time a card finishes, or for each thing a standing card uses or makes. Any other waits for something
    that no card does, such as a raid or a state's count going up."""
    if set(town_stores(effect)) & NO_STORE or effect.out_of is not None or effect.after is not None:
        return False
    if effect.per is Per.EACH:
        return bool(effect.each) and all(isinstance(t, CardTarget) for t in effect.each)
    return effect.per is Per.ONCE or effect.per is Per.USED and bool(effect.each) and all(isinstance(t, StoreTarget) for t in effect.each)


def by_store(rates: Iterable[Effect]) -> dict[StoreId, tuple[Effect, ...]]:
    """By each store that they reach, in their order."""
    out: dict[StoreId, tuple[Effect, ...]] = {}
    for rate in rates:
        for store in town_stores(rate):
            out[store] = (*out.get(store, ()), rate)
    return out


def starts(effect: Effect) -> bool:
    """What the town's store holds as its count begins. One with a scope is of some other place's store."""
    return effect.on is On.STORE and effect.op is Do.SET and effect.per is Per.ONCE and effect.scope is None and effect.unit is None


def shares_in(share: Effect, rate: Effect) -> bool:
    """A yield by the day multiplies what a rate brings into a store that both reach, where both name the same scope."""
    return (rate.on is On.STORE and rate.op is Do.ADD and bool(set(share.within) & set(rate.within))
            and bool(set(town_stores(share)) & set(town_stores(rate))))


def spoils(effect: Effect) -> bool:
    """A part of what is there, lost by the day or night, or once a season. A season's part of anything but a place's stores, such as
    what some beds bear, is something else."""
    by_season = effect.per is Per.SEASON and bool(town_stores(effect)) and all(isinstance(w, PlaceTarget) for w in effect.within)
    return effect.unit == "fraction" and effect.on in (On.STORE, On.NEED) and (effect.per in (Per.DAY, Per.NIGHT) or by_season)
