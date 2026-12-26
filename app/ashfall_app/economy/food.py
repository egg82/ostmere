"""What a party takes with it as it leaves, beside the card's price (ruling 338)."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ..design.cards import ByParty, Card
from ..design.effects import CardTarget, Do, Effect, On
from ..design.ids import EffectId
from ..engine.core.ids import CardId, StoreId
from ..engine.core.units import QUANTITY_SCALE
from .plan import town_stores
from .settling.signs import signed
from .state import Trip
from .stores import Town, acts, scaled
from .went import acts_on, as_it_went, walkers

IN_THE_POT = EffectId("ii-1/r_walk_stew_raw")
"""The raw food that a walk takes in place of its strips, as much of it."""
STRIPS, MEALS = StoreId("smoked_strips"), StoreId("meals")


def stewed[N: (int, Fraction)](town: Town, card: CardId, price: Mapping[StoreId, N]) -> Mapping[StoreId, N]:
    """The price with its strips as meals, while the rate acts on the card."""
    rate = town.plan.catalogue.effects.get(IN_THE_POT)
    if not price.get(STRIPS) or rate is None or CardTarget(card) not in rate.each or not acts(town, rate):
        return price
    out = dict(price)
    strips = out.pop(STRIPS)
    out[MEALS] = out[MEALS] + strips if MEALS in out else strips
    return out


def is_food(card: Card, effect: Effect) -> bool:
    """A need that comes with a card people go out on. What such a card gives or loses by the way still comes as it ends."""
    return effect.on is On.NEED and isinstance(card.doer, ByParty)


def fed(town: Town, card: Card, trip: Trip, price: Mapping[StoreId, int]) -> Mapping[StoreId, int]:
    """The price with the food in it, in engine units by store. A rate that sets a need stands in for the price in that store, and
    the others add to it or make it less."""
    out, added = dict(price), dict[StoreId, int]()
    if any(is_food(card, effect) for effect in town.plan.with_card.get(card.id, ())):
        leaving = replace(town, facts=as_it_went(town, card.id, trip, trip.settings))
        for effect in town.plan.with_card[card.id]:
            if is_food(card, effect) and acts_on(leaving, effect, trip):
                for store in town_stores(effect):
                    each = signed(effect) * scaled(leaving, effect, store) * walkers(effect, card.id, trip, {})
                    more = -int(each * QUANTITY_SCALE)
                    if effect.op is Do.SET:
                        out[store] = more
                    else:
                        added[store] = added.get(store, 0) + more
    return stewed(town, card.id, {store: max(0, out.get(store, 0) + added.get(store, 0)) for store in {**out, **added}})
