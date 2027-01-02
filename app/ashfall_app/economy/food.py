"""What a party takes with it as it leaves, beside the card's price (ruling 338), and out of which stores (EN111)."""
from collections.abc import Callable, Mapping
from dataclasses import replace
from fractions import Fraction

from ..design.cards import ByParty, Card
from ..design.catalogue import Catalogue
from ..design.effects import CardTarget, Do, Effect, Measured, On
from ..design.ids import EffectId
from ..design.until_change.same import Same
from ..engine.core.ids import CardId, StoreId
from ..engine.core.units import QUANTITY_SCALE
from .limits.floors import spare
from .limits.kinds import fewer_fed
from .plan import town_stores
from .settling.signs import signed
from .state import UNTOUCHED, Economy, Trip
from .stores import Town, acts, scaled
from .went import acts_on, as_it_went, walkers

IN_THE_POT = EffectId("ii-1/r_walk_stew_raw")
"""The raw food that a walk takes in place of its strips, as much of it."""
STRIPS, MEALS = StoreId("smoked_strips"), StoreId("meals")
_SPARING: Same[tuple[Effect, ...]] = Same()
COOKED = EffectId("ii-1/r_walk_stew")
"""What a walk that took meals brings less. It goes by what the party paid, not by what the kitchen is now (EN111)."""
ATE = "ate_meals:"
"""A tally by pay, for a pay that COOKED is on: there while the walk it pays took meals."""


def noted(town: Town, card: Card, paid: Callable[[], Mapping[StoreId, int]]) -> Economy:
    """With it noted for the pays of `card`, which come once `paid` is gone from it."""
    keys = [ATE + pay.id for pay, _ in card.pays if any(rate.id == COOKED for rate in town.plan.on_pay.get(pay.id, ()))]
    if not keys:
        return town.economy
    tallies = {name: n for name, n in town.economy.tallies.items() if name not in keys}
    return replace(town.economy, tallies={**tallies, **dict.fromkeys(keys, 1)} if paid().get(MEALS) else tallies)


def stewed[N: (int, Fraction)](town: Town, card: CardId, price: Mapping[StoreId, N]) -> Mapping[StoreId, N]:
    """The price with its strips as meals, while the rate acts on the card."""
    rate = town.plan.catalogue.effects.get(IN_THE_POT)
    if not price.get(STRIPS) or rate is None or CardTarget(card) not in rate.each or not acts(town, rate):
        return price
    out = dict(price)
    strips = out.pop(STRIPS)
    out[MEALS] = out[MEALS] + strips if MEALS in out else strips
    return out


def _sparing(catalogue: Catalogue) -> tuple[Effect, ...]:
    """The rates that have an `instead_of`. One that takes the whole price goes before one that takes a set number."""
    return tuple(sorted((e for e in catalogue.effects.values() if e.instead_of), key=lambda e: not isinstance(e.amount, Measured)))


def spared(town: Town, card: CardId, price: Mapping[StoreId, int]) -> Mapping[StoreId, int]:
    """The price, in engine units by store, with what each `instead_of` rate's own store has, in the pile or to spare, standing in one
    for one for the stores that it spares."""
    out = dict(price)
    pile = town.economy.cards.get(card, UNTOUCHED).pile
    for rate in _SPARING.of(town.plan.catalogue, lambda: _sparing(town.plan.catalogue)):
        if CardTarget(card) in rate.each and acts(town, rate):
            own = town_stores(rate)[0]
            most = sum(out.get(s, 0) for s in rate.instead_of)
            if not isinstance(rate.amount, Measured):
                most = min(most, int(rate.amount * QUANTITY_SCALE))
            take = left = min(most, pile.get(own, 0) + spare(town, own, town.plan.catalogue.cards[card]))
            for store in rate.instead_of:
                if cut := min(left, out.get(store, 0)):
                    out[store] -= cut
                    left -= cut
            if take:
                out[own] = out.get(own, 0) + take
    return out


def is_food(card: Card, effect: Effect) -> bool:
    """A need that comes with a card people go out on. What such a card gives or loses by the way still comes as it ends."""
    return effect.on is On.NEED and isinstance(card.doer, ByParty)


def fed(town: Town, card: Card, trip: Trip, price: Mapping[StoreId, int]) -> Mapping[StoreId, int]:
    """The price with the food in it, in engine units by store. A rate that sets a need stands in for the price in that store, and
    the others add to it or make it less."""
    out, added, fewer = dict(price), dict[StoreId, int](), 0
    if any(is_food(card, effect) for effect in town.plan.with_card.get(card.id, ())):
        leaving = replace(town, facts=as_it_went(town, card.id, trip, trip.settings))
        for effect in town.plan.with_card[card.id]:
            if is_food(card, effect) and acts_on(leaving, effect, trip):
                if fewer_fed(effect):
                    fewer += _walkers_food(town, card, effect)
                    continue
                for store in town_stores(effect):
                    each = signed(effect) * scaled(leaving, effect, store) * walkers(effect, card.id, trip, {})
                    more = -int(each * QUANTITY_SCALE)
                    if effect.op is Do.SET:
                        out[store] = more
                    else:
                        added[store] = added.get(store, 0) + more
    return _less(stewed(town, card.id, {store: max(0, out.get(store, 0) + added.get(store, 0)) for store in {**out, **added}}), fewer)


def _walkers_food(town: Town, card: Card, fewer: Effect) -> int:
    """What so many walkers eat on this walk, by the rate that feeds each one past the first two, in engine units."""
    assert isinstance(fewer.amount, Fraction)
    return int(sum(-signed(e) for e in town.plan.with_card[card.id] if e.walkers and is_food(card, e)) * fewer.amount * QUANTITY_SCALE)


def _less(price: Mapping[StoreId, int], fewer: int) -> Mapping[StoreId, int]:
    """The price with that much less food: off the strips, then off the meals that the pot takes them as."""
    out = dict(price)
    for store in (STRIPS, MEALS):
        if cut := min(fewer, out.get(store, 0)):
            out[store] -= cut
            fewer -= cut
    return out
