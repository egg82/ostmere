"""The counts that the town keeps as a store."""
from collections.abc import Mapping

from ...engine.core.ids import CardId, StoreId
from ..cards import Card
from ..ids import StateId
from ..records import Heap, StateDef


def heaps_of(states: Mapping[StateId, StateDef], cards: Mapping[CardId, Card]) -> Mapping[StoreId, Heap]:
    carried = {card.standing.out_of: card.standing.makes[0][0] for card in cards.values() if card.standing and card.standing.out_of}
    return {name: Heap(int(str(states[StateId(name)].start)), makes) for name, makes in carried.items()}
