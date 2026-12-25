"""What a rate's cart carries, where that is something else than the rate brings."""
from dataclasses import dataclass

from ..ids import EffectId


@dataclass(frozen=True)
class CartLoad:
    """What `rate` takes leaves the store with each cart, and one of it counts for `worth`'s share where it arrives."""

    rate: EffectId
    worth: EffectId
