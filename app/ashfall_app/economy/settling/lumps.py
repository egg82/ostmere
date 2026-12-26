"""When a store that something takes of a load at a time is full, or at nothing (707). Its rate is a day's share of the loads, so its
times can't go by the rate."""
from fractions import Fraction

from .spans import moved, reaches

A_DAY = 86_400
MOST = 400
"""Days looked ahead."""


def by_loads(rate: Fraction, now: int, there: int, top: int | None, least: int, load: int, first: int,
             past: Fraction = Fraction(0)) -> tuple[int | None, int | None]:
    """The first second the store is full, and the first it is at nothing; None where it isn't within `MOST` days, and no filling is
    looked for past an emptying. `rate` is what moves it between loads, `least` what a load leaves there, `load` what is taken at
    `first` and every day after. `past` moves it in `rate`'s place while it is past its room, 0 or below (847). Amounts are in engine units."""
    fills, held, at, taking, before = None, there, now, first, None
    for _ in range(MOST):
        if top is not None and held > top:
            down = reaches(past, at, top - held)
            if down is None or down >= taking:
                held, at = held + moved(past, at, taking), taking
            else:
                held, at = top, down
        if fills is None and top is not None and held < top and (full := reaches(rate, at, top - held)) is not None and full <= taking:
            fills = full
        if held > 0 and (out := reaches(rate, at, -held)) is not None and out <= taking:
            return fills, out
        gain = moved(rate, at, taking)
        grown = held + gain if top is None or gain <= 0 else max(held, min(held + gain, top))   # as a gift goes in (changes.shift)
        held = max(0, grown)
        took = min(load, max(0, held - least))
        held -= took
        if took and not held:
            return fills, taking
        # A day that leaves no less than the one before has every later one do the same.
        if before is not None and held >= before and (held == before or fills is not None or top is None):
            break
        before, at, taking = held, taking, taking + A_DAY
    return fills, None
