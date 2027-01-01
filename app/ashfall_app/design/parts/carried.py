"""What a stretch leaves in the save as it ends: the rows of its carried.jsonl. Whatever no row names ends with the stretch."""
from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction

from ...engine.core.ids import StoreId
from ..cards import Card
from ..conditions import Condition
from ..effects import Effect, StoreTarget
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
    """Its finished stages stay. With `to`, a rule that taps it taps that card from then on, and what lies on it is that card's load."""
    SHARE = "share"
    """Its share of every mix goes to the card `to`."""
    BUILD = "build"
    """It ends, and what it took of the stores in `back` goes back into them. `leaves` is set if there was any. Where the row
    `stands`, a finished one does not end: its stages stay and nothing goes back."""
    OUTLIVES = "outlives"
    """The card or rate goes on until `until`, which may read a later stretch. A scene record isn't drawn while `until` holds. A card's share of every mix is the card `to`'s from then on."""
    CHOICE = "choice"
    """The answer given to the question `id` goes on in the state `to`, as the value that `values` pairs it with."""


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
    values: tuple[tuple[str, str], ...] = ()
    stands: bool = False


def left_behind(rows: tuple[Carry, ...], cards: Iterable[Card], effects: Iterable[Effect]) -> frozenset[StoreId]:
    """The stores of the stretches that are carried, but for those that a row keeps under the name it gives."""
    ends = {row.stretch for row in rows}
    named = {t.store for e in effects if e.id.split("/")[0] in ends for t in e.reaches if isinstance(t, StoreTarget)}
    for card in cards:
        if card.stretch in ends:
            work = card.standing
            named |= {*card.brings, *(s for case in card.inputs for s in case.value), *((s for s, _ in (*work.makes, *work.takes)) if work else ())}
    return frozenset(named) - {StoreId(row.to or row.id) for row in rows if row.keeps in (Keeps.STORE, Keeps.COUNT)}
