"""What a stretch leaves in the save as it ends: the rows of its carried.jsonl. Whatever no row names ends with the stretch."""
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction

from ...engine.core.ids import StoreId
from ..conditions import Condition
from ..ids import StateId, StretchId


class Keeps(Enum):
    """What the row's `id` is, and what becomes of it."""

    STATE = "state"
    """It stays as it is set."""
    STORE = "store"
    """What it holds is in the store `to`."""
    COUNT = "count"
    """It is set to `amount`, whatever was there."""
    CARD = "card"
    """Its finished stages stay."""
    SHARE = "share"
    """Its share of every mix goes to the card `to`."""
    BUILD = "build"
    """It ends, and what it took of the stores in `back` goes back into them. `leaves` is set if there was any."""
    OUTLIVES = "outlives"
    """The card or rate goes on until `until`, which may read a later stretch. A scene record isn't drawn while `until` holds. A card's share of every mix is the card `to`'s from then on."""


@dataclass(frozen=True)
class Carry:
    stretch: StretchId
    keeps: Keeps
    id: str
    to: str | None = None
    amount: Fraction | None = None
    back: tuple[StoreId, ...] = ()
    leaves: StateId | None = None
    until: Condition | None = None
