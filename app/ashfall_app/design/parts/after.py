"""When a rate pays after another's hours."""
from dataclasses import dataclass

from ..ids import EffectId


@dataclass(frozen=True)
class After:
    """It pays at this many dawns after the hours of `rate` are worked off."""

    rate: EffectId
    days: int
