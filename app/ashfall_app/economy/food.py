"""What a party takes with it as it leaves, beside the card's price (ruling 338)."""
from collections.abc import Mapping
from dataclasses import replace

from ..design.cards import ByParty, Card
from ..design.effects import Effect, On
from ..engine.core.ids import StoreId
from ..engine.core.units import QUANTITY_SCALE
from .plan import signed, town_stores
from .state import Trip
from .stores import Town, acts, scaled
from .went import as_it_went, walkers


def is_food(card: Card, effect: Effect) -> bool:
    """A need that comes with a card people go out on. What such a card gives or loses by the way still comes as it ends."""
    return effect.on is On.NEED and isinstance(card.doer, ByParty)


def food(town: Town, card: Card, trip: Trip) -> Mapping[StoreId, int]:
    """Engine units by store, below 0 for a rate that makes the price less."""
    out: dict[StoreId, int] = {}
    if any(is_food(card, effect) for effect in town.plan.with_card.get(card.id, ())):
        leaving = replace(town, facts=as_it_went(town, card.id, trip, trip.settings))
        for effect in town.plan.with_card[card.id]:
            if is_food(card, effect) and acts(leaving, effect):
                for store in town_stores(effect):
                    each = signed(effect) * scaled(leaving, effect, store) * walkers(effect, card.id, trip, {})
                    out[store] = out.get(store, 0) - int(each * QUANTITY_SCALE)
    return out
