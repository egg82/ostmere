"""What a party takes with it as it leaves, beside the card's price (ruling 338)."""
from collections.abc import Mapping
from dataclasses import replace

from ..design.cards import ByParty, Card
from ..design.effects import Do, Effect, On
from ..engine.core.ids import StoreId
from ..engine.core.units import QUANTITY_SCALE
from .plan import town_stores
from .settling.signs import signed
from .state import Trip
from .stores import Town, scaled
from .went import acts_on, as_it_went, walkers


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
    return {store: max(0, out.get(store, 0) + added.get(store, 0)) for store in out.keys() | added.keys()}
