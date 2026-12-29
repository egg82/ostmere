"""Which way an amount goes."""
from fractions import Fraction

from ...design.effects import Do, Effect, On

OUTGOING = {On.NEED}
"""The kinds whose amount is written as what is taken."""


def signed(effect: Effect) -> Fraction:
    """The amount as what goes into the store, below 0 for out of it."""
    assert isinstance(effect.amount, Fraction)
    return -effect.amount if (effect.op is Do.TAKE) != (effect.on in OUTGOING) else effect.amount
