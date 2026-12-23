"""What a name in sum-names.jsonl counts its days from."""
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ...engine.core.ids import CardId
from ..ids import StateId


@dataclass(frozen=True)
class StageSince:
    """Since that stage of the card that `cards` has for the state's value."""

    state: StateId
    stage: int
    cards: Mapping[str, CardId]

    @classmethod
    def read(cls, field: Any) -> "StageSince":
        return cls(StateId(field["state"]), int(field["stage"]), {str(k): CardId(v) for k, v in field["cards"].items()})
