"""The counts that the town keeps as a store."""
from collections.abc import Mapping

from ...engine.core.ids import CardId, StoreId
from ..cards import Card
from ..effects import Effect, On, StateTarget
from ..ids import EffectId, StateId
from ..records import Heap, StateDef, StateKind


def heaps_of(states: Mapping[StateId, StateDef], cards: Mapping[CardId, Card],
             effects: Mapping[EffectId, Effect]) -> Mapping[StoreId, Heap]:
    """The counts that a card carries out of or a rate draws on."""
    carried = {card.standing.out_of: card.standing.makes[0][0] for card in cards.values() if card.standing and card.standing.out_of}
    drawn = {StoreId(t.state): t.state for e in effects.values() if e.on is On.STORE for t in e.reaches
             if isinstance(t, StateTarget) and states[t.state].measured and states[t.state].kind is StateKind.COUNT}
    return {name: Heap(int(str(states[StateId(name)].start)), carried.get(name)) for name in (*carried, *drawn)}
