"""When a store that something takes of a load at a time is full, or at nothing (707). Its rate is a day's share of the loads, so its
times can't go by the rate."""
from collections.abc import Sequence
from dataclasses import dataclass, replace
from fractions import Fraction

from .spans import moved, reaches

A_DAY = 86_400
MOST = 400
"""Days looked ahead, and the most loads of a rule."""


@dataclass(frozen=True)
class Laid:
    """The loads that a rule lays. Each takes `size` whole, at `due` or as soon after it as `need` is there, and the next is due
    `lasts` seconds later."""

    due: int
    lasts: int
    size: int
    need: int


def _ready(load: Laid, rate: Fraction, at: int, held: int) -> int | None:
    """When the load is laid, if `rate` alone moves the store till then. None: never."""
    there = at if held >= load.need else reaches(rate, at, load.need - held)
    return None if there is None else max(load.due, there)


def _span(rate: Fraction, past: Fraction, at: int, to: int, held: int, top: int | None) -> tuple[int, int | None, int | None]:
    """What is held at `to` with no load taken, and when in between it is full and at nothing."""
    if top is not None and held > top:
        down = reaches(past, at, top - held)
        if down is None or down >= to:
            return held + moved(past, at, to), None, None
        held, at = top, down
    full = reaches(rate, at, top - held) if top is not None and held < top else None
    out = reaches(rate, at, -held) if held > 0 else None
    gain = moved(rate, at, to)
    grown = held + gain if top is None or gain <= 0 else max(held, min(held + gain, top))   # as a gift goes in (changes.shift)
    return max(0, grown), full if full is not None and full <= to else None, out if out is not None and out <= to else None


def by_loads(rate: Fraction, now: int, there: int, top: int | None, least: int, load: int, first: int,
             past: Fraction = Fraction(0), laid: Sequence[Laid] = ()) -> tuple[int | None, int | None]:
    """The first second the store is full, and the first it is at nothing; None where it isn't within `MOST` days, and no filling is
    looked for past an emptying. `rate` is what moves it between loads, `least` what a load of a day leaves there, `load` what is taken
    at `first` and every day after, and `laid` the loads of rules. `past` moves it in `rate`'s place while it is past its room, 0 or
    below (847). Amounts are in engine units."""
    fills, held, at, taking, before = None, there, now, first, None
    loads, count, low = list(laid), 0, dict[int, int]()
    for _ in range(MOST):
        while True:
            ready = [(when, n) for n, one in enumerate(loads) if (when := _ready(one, rate, at, held)) is not None and when <= taking]
            to, n = min(ready, default=(taking, None))
            held, full, out = _span(rate, past, at, to, held, top)
            at, fills = to, fills if fills is not None else full
            if out is not None or loads and fills is not None and rate >= 0 and not load:   # once full, nothing but a cart runs it out
                return fills, out
            if n is None:
                break
            held, count = held - loads[n].size, count + 1
            loads[n] = replace(loads[n], due=to + loads[n].lasts)
            # One rule's loads that leave no more than the one before did have every later one do the same.
            never = len(loads) == 1 and not load and fills is None and rate >= 0 and n in low and held <= low[n]
            low[n] = held
            if never or count >= MOST:
                return fills, None
        took = min(load, max(0, held - least))
        held -= took
        if took and not held:
            return fills, taking
        # A day that leaves no less than the one before has every later one do the same.
        if not loads and before is not None and held >= before and (held == before or fills is not None or top is None):
            break
        before, taking = held, taking + A_DAY
    return fills, None
