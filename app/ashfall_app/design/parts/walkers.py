"""How a rate counts walkers, and how one raises what others give to a least figure: content/reset/sheets/vocabulary/effect-fields.jsonl."""
from dataclasses import dataclass

from ...engine.core.ids import CardId
from ..ids import EffectId, StateId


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


@dataclass(frozen=True)
class Floor:
    """This effect sets no figure. In what it reaches, first add up the `of` effects that hold, raise the sum to `amount` if
    it is under, and only then apply the `before` effects. Each share of a base among those is of the raised sum, a TIMES
    one being its amount less one of it, and the shares are added together, never compounded."""

    of: tuple[EffectId, ...]
    before: tuple[EffectId, ...]
