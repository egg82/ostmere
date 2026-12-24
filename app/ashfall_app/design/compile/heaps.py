"""The counts that the town keeps as a store."""
from collections.abc import Container, Mapping
from dataclasses import replace

from ...engine.core.ids import CardId, StoreId
from ..cards import Card
from ..effects import Effect, On, StateTarget, StoreTarget
from ..ids import EffectId, StateId
from ..parts.counted import Heap
from ..records import StateDef, StateKind


def heaps_of(states: Mapping[StateId, StateDef], cards: Mapping[CardId, Card],
             effects: Mapping[EffectId, Effect]) -> Mapping[StoreId, Heap]:
    """The counts that a card carries out of or a rate draws on."""
    carried = {card.standing.out_of: card.standing.makes[0][0] for card in cards.values() if card.standing and card.standing.out_of}
    drawn = {StoreId(t.state): t.state for e in effects.values() if e.on is On.STORE for t in e.reaches
             if isinstance(t, StateTarget) and states[t.state].measured and states[t.state].kind is StateKind.COUNT}
    return {name: Heap(int(str(states[StateId(name)].start)), carried.get(name)) for name in (*carried, *drawn)}


def on_heap(effect: Effect, heaps: Container[StoreId]) -> Effect:
    """A rate on a count that the town keeps as a store reaches that store."""
    if effect.on is not On.STORE:
        return effect
    return replace(effect, reaches=tuple(StoreTarget(StoreId(t.state)) if isinstance(t, StateTarget) and StoreId(t.state) in heaps else t
                                         for t in effect.reaches))
