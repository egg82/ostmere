"""The carts that a load ties up (format.md, "Rates")."""
from fractions import Fraction

from ...design.effects import Effect
from ..shares import NONE
from ..stores import Town, cut


def cart_days(town: Town, effect: Effect) -> Fraction:
    """For the load as it is now: what it says, by every acting rate of `cart_days` that lists it. Its loads stay."""
    return (effect.cart_days or NONE) * cut(town, effect, days=True)
