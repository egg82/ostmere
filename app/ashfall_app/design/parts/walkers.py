"""How a rate counts walkers: content/reset/sheets/vocabulary/effect-fields.jsonl."""
from dataclasses import dataclass

from ...engine.core.ids import CardId
from ..ids import StateId


@dataclass(frozen=True)
class Most:
    """On `card` alone, no more walkers count than `of` less `less` as it stood before that walk's own marks, never below
    none."""

    card: CardId
    of: int
    less: StateId


@dataclass(frozen=True)
class Walkers:
    """`each` is walks, and the effect counts once for each walker who went on one, the player included, as the walk finishes,
    not once for the walk. Who went is the card's own party."""

    less: int = 0
    """This many of the party don't count, and the count is never below none."""
    most: Most | None = None
