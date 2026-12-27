"""The steps of a build's stage."""
import math
from fractions import Fraction

STEPS = ((10, 6), (20, 12), (30, 24))
"""A step for each so many minutes of a stage's work, and no more than so many of them."""


def steps(work: Fraction) -> int:
    """The equal steps that a stage of so many hand-hours has, each a tap (SC23): one for each hour, or more where `STEPS` has more."""
    return max(math.ceil(work), *(min(math.ceil(work * 60 / minutes), most) for minutes, most in STEPS))
