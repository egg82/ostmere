"""Amounts that depend on levels not yet known, and the search for those levels. Exact throughout."""
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from fractions import Fraction

ZERO = Fraction(0)
type Slopes = Mapping[int, Fraction]


@dataclass(frozen=True)
class Form:
    """What it comes to at the levels being tried, and how much it moves with each of them there."""

    value: Fraction = ZERO
    slopes: Slopes = field(default_factory=dict[int, Fraction])

    def __add__(self, other: "Form") -> "Form":
        if not other.slopes:
            return Form(self.value + other.value, self.slopes)
        return Form(self.value + other.value,
                    {k: self.slopes.get(k, ZERO) + other.slopes.get(k, ZERO) for k in {**self.slopes, **other.slopes}})

    def __sub__(self, other: "Form") -> "Form":
        return self + other.by(Fraction(-1))

    def by(self, n: Fraction) -> "Form":
        return Form(self.value * n, {k: v * n for k, v in self.slopes.items()})


NOTHING = Form()


def fixed(value: Fraction) -> Form:
    return Form(value)


def total(forms: Iterable[Form]) -> Form:
    value, slopes = ZERO, dict[int, Fraction]()
    for form in forms:
        value += form.value
        for k, v in form.slopes.items():
            slopes[k] = slopes.get(k, ZERO) + v
    return Form(value, slopes)

HALVES = 2


@dataclass(frozen=True)
class Left:
    """How one level stands: what it leaves over, below 0 when more is used than there is, and the level past which nothing is held back by
    it. None for `over` is without end."""

    over: Form | None
    top: Fraction


type Levels = tuple[Fraction | None, ...]
"""None holds nothing back."""
type Tried = Callable[[tuple[Form | None, ...]], tuple[Left, ...]]


class Unsettled(ValueError):
    """No start led to levels that fit."""


STARTS: tuple[Fraction | None, ...] = (ZERO, Fraction(1, 10**6), None, Fraction(1))
"""Nothing comes first: a ring of cards that each wait for the one before must not find itself running on nothing. More starts, or
more HALVES, find almost no more answers and make the towns that have none slow."""


def levels(count: int, tried: Tried) -> Levels:
    """Levels at which each either holds nothing back, with nothing used that isn't there, or leaves nothing over, or is at 0 with
    nothing to give. Every amount is made of straight pieces, so each step solves the piece it stands on. There are only so many
    pieces, so the steps get there or come back to where they have been. Then they go on from half way between the last two, and after
    HALVES of those from the next start, so this ends."""
    for start in STARTS:
        at, last, been, halves = (start,) * count, (start,) * count, set[Levels](), 0
        while halves <= HALVES:
            if at in been:
                at, halves = tuple(_between(x, y) for x, y in zip(at, last, strict=True)), halves + 1
            been.add(at)
            moved, ok = _step(at, tried)
            if ok:
                return at
            at, last = moved, at
    raise Unsettled(f"{count} levels")


def _between(x: Fraction | None, y: Fraction | None) -> Fraction | None:
    return y if x is None else x if y is None else (x + y) / 2


def _forms(at: Levels) -> tuple[Form | None, ...]:
    return tuple(None if x is None else Form(x, {i: Fraction(1)}) for i, x in enumerate(at))


def _step(at: Levels, tried: Tried) -> tuple[Levels, bool]:
    left = tried(_forms(at))
    if all(_fits(x, how) for x, how in zip(at, left, strict=True)):
        return at, True
    turned = tuple(_turned(x, how) for x, how in zip(at, left, strict=True))
    if turned != at:
        left = tried(_forms(turned))
    moving = {i: how.over for i, (x, how) in enumerate(zip(turned, left, strict=True))
              if x is not None and how.over is not None and not (x == 0 and how.over.value <= 0)}
    idle = _idle(moving)
    at = tuple(_nudged(x, moving[i].value) if i in idle and x is not None else x for i, x in enumerate(turned))
    return _solved(at, {i: form for i, form in moving.items() if i not in idle}), False


def _idle(moving: Mapping[int, Form]) -> set[int]:
    """Levels that nothing hangs on here, because another holds back all that they would."""
    idle = set[int]()
    while more := moving.keys() - idle - {k for i, form in moving.items() if i not in idle for k, n in form.slopes.items() if n}:
        idle |= more
    return idle


def _nudged(x: Fraction, over: Fraction) -> Fraction | None:
    return None if over > 0 else ZERO if over < 0 else x


def _turned(x: Fraction | None, how: Left) -> Fraction | None:
    """One that holds nothing back is let go, and one that should hold something back does from its top down."""
    if how.over is None:
        return None
    if x is None or x > how.top:
        return None if how.over.value > 0 else how.top
    return x


def _fits(x: Fraction | None, how: Left) -> bool:
    if x is None or how.over is None:
        return x is None and (how.over is None or how.over.value >= 0)
    return how.over.value == 0 or x == 0 and how.over.value <= 0


def _solved(at: Levels, moving: Mapping[int, Form]) -> Levels:
    """Where everything `moving` leaves nothing over, on this piece. A level that none of them hangs on stays where it is."""
    rows = [({k: v for k, v in form.slopes.items() if k in moving and v}, -form.value) for form in moving.values()]
    by: dict[int, tuple[dict[int, Fraction], Fraction]] = {}
    for row, to in rows:
        for k, (known, there) in by.items():
            if n := row.pop(k, ZERO):
                row, to = _less(row, known, n), to - n * there
        k = next(iter(row), None)
        if k is None:
            continue
        n = row.pop(k)
        row, to = {j: v / n for j, v in row.items()}, to / n
        for j, (known, there) in by.items():
            if m := known.pop(k, ZERO):
                by[j] = _less(known, row, m), there - m * to
        by[k] = row, to
    return tuple(x if x is None or i not in by else max(ZERO, x + by[i][1]) for i, x in enumerate(at))


def _less(row: dict[int, Fraction], other: Mapping[int, Fraction], n: Fraction) -> dict[int, Fraction]:
    out = dict(row)
    for k, v in other.items():
        if (left := out.pop(k, ZERO) - n * v):
            out[k] = left
    return out
