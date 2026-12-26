"""The wait that a rate's `after` puts on it."""
from dataclasses import dataclass

from ...engine.core.ids import CardId
from ..ids import EffectId


@dataclass(frozen=True)
class After:
    """It does nothing until this many dawns after the hours of `rate` are worked off, or after `card` was finished. With a card that
    the rate counts the stages of, each stage's part waits from its own."""

    days: int
    rate: EffectId | None = None
    card: CardId | None = None
