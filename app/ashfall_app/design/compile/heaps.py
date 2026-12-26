"""The counts that the town keeps as a store."""
from collections.abc import Container, Mapping
from dataclasses import replace
from fractions import Fraction

from ...engine.core.ids import CardId, StoreId
from ..cards import Card
from ..effects import ConsumerTarget, Do, Effect, Flow, On, Per, PlaceTarget, StateTarget, StoreTarget
from ..ids import ConsumerId, EffectId, PlaceId, StateId
from ..parts.counted import Heap
from ..records import StateDef, StateKind


def heaps_of(states: Mapping[StateId, StateDef], cards: Mapping[CardId, Card],
             effects: Mapping[EffectId, Effect]) -> Mapping[StoreId, Heap]:
    """The counts that a card carries out of or a rate draws on."""
    carried = {card.standing.out_of: card.standing.makes[0][0] for card in cards.values() if card.standing and card.standing.out_of}
    drawn = {StoreId(t.state): t.state for e in effects.values() if e.on is On.STORE for t in e.reaches
             if isinstance(t, StateTarget) and states[t.state].measured and states[t.state].kind is StateKind.COUNT}
    kept = {StoreId(KEPT_AT[w.place, t.store]): Heap(int(e.amount), None) for e in effects.values() for w, t in at_place(e)
            if e.on is On.STORE and e.op is Do.SET and e.per is Per.ONCE and isinstance(e.amount, Fraction)}
    tank = {FAR_OIL: Heap(0, None)} if any(_for_the_far_pair(e) for e in effects.values()) else {}
    return {name: Heap(int(str(states[StateId(name)].start)), carried.get(name)) for name in (*carried, *drawn)} | kept | tank


POST_FUEL = StoreId("post_fuel")
POST_MEALS = StoreId("post_meals")
KEPT_AT: Mapping[tuple[PlaceId, StoreId], StoreId] = {(PlaceId("post"), StoreId("charcoal")): POST_FUEL,
                                                      (PlaceId("post"), StoreId("meals")): POST_MEALS}
"""What a place keeps of a store apart from the town's, and the heap it is (EN117). It starts at the rate that sets it once."""
FAR_OIL, FAR_PAIR = StoreId("far_oil"), ConsumerTarget(ConsumerId("game:far_lamps"))
"""The far pair's own tank (EN130), which starts empty: oil put on the road for those two lamps goes into it."""


def _for_the_far_pair(effect: Effect) -> bool:
    return effect.on is On.STORE and effect.within == (FAR_PAIR,) and effect.reaches == (StoreTarget(StoreId("lamp_nights")),)


def at_place(effect: Effect) -> list[tuple[PlaceTarget, StoreTarget]]:
    """None for what a raid takes on the way there, which never got to the place (EN160)."""
    return [(w, t) for w in effect.within if isinstance(w, PlaceTarget) for t in effect.reaches
            if isinstance(t, StoreTarget) and (w.place, t.store) in KEPT_AT and Flow.RAIDS not in effect.each]


def on_heap(effect: Effect, heaps: Container[StoreId]) -> Effect:
    """A rate on a count that the town keeps as a store reaches that store, and one at a place reaches what is kept there."""
    if there := {t: StoreTarget(KEPT_AT[w.place, t.store]) for w, t in at_place(effect)}:
        return replace(effect, reaches=tuple(there.get(t, t) if isinstance(t, StoreTarget) else t for t in effect.reaches), scope=None)
    if _for_the_far_pair(effect):
        return replace(effect, reaches=(StoreTarget(FAR_OIL),), within=(), scope=None)
    if effect.on is not On.STORE:
        return effect
    return replace(effect, reaches=tuple(StoreTarget(StoreId(t.state)) if isinstance(t, StateTarget) and StoreId(t.state) in heaps else t
                                         for t in effect.reaches))
