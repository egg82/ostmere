"""The steps of a build's stage."""
import math
from fractions import Fraction

STEPS = ((10, 6), (20, 12), (30, 24))
"""A step for each so many minutes of a stage's work, and no more than so many of them."""
LEAST = Fraction(1, 10)
"""Under so much of a step left to a notch, the hands go on to the one after."""


def notch(whole: int, count: int, done: int) -> int:
    """What is done where the step ends that is begun with `done` of `whole`, cut into `count` steps."""
    step = Fraction(whole, count)
    n = math.floor(done / step) + 1
    return min(whole, math.ceil(step * (n + (step * n - done < step * LEAST))))


def steps(work: Fraction) -> int:
    """The equal steps that a stage of so many hand-hours has, each a tap (SC23): one for each hour, or more where `STEPS` has more."""
    return max(math.ceil(work), *(min(math.ceil(work * 60 / minutes), most) for minutes, most in STEPS))
