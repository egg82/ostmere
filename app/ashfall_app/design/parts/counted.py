"""What is counted: the days since something, by a name in sum-names.jsonl, and what lies in a heap."""
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ...engine.core.ids import CardId, StoreId
from ..ids import StateId


@dataclass(frozen=True)
class Heap:
    """A count that the town keeps as a store: it has no cap, nothing is shown of it, and it isn't in `Catalogue.stores`."""

    start: int
    makes: StoreId | None
    """What a standing card carries out of it (`out_of`)."""


@dataclass(frozen=True)
class StageSince:
    """Since that stage of the card that `cards` has for the state's value."""

    state: StateId
    stage: int
    cards: Mapping[str, CardId]

    @classmethod
    def read(cls, field: Any) -> "StageSince":
        return cls(StateId(field["state"]), int(field["stage"]), {str(k): CardId(v) for k, v in field["cards"].items()})
