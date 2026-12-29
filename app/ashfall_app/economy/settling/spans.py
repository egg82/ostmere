"""What a steady rate comes to between two seconds, and when it gets somewhere."""
import math
from fractions import Fraction

from ...engine.core.units import RATE_SCALE


def moved(rate: Fraction, since: int, to: int) -> int:
    """Engine units at `rate` items an hour. Spans add up exactly wherever they are cut."""
    return math.floor(rate * RATE_SCALE * to) - math.floor(rate * RATE_SCALE * since)


def reaches(rate: Fraction, since: int, by: int) -> int | None:
    """The first second at which `moved` is `by` or past it, None when the rate goes the other way."""
    a_second = rate * RATE_SCALE
    target = by + math.floor(a_second * since)
    if rate > 0 and by > 0:
        return math.ceil(target / a_second)
    if rate < 0 and by < 0:
        return math.floor((target + 1) / a_second) + 1
    return None
