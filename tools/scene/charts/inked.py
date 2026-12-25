"""Small things in ink, as they are drawn on a sheet that holds a whole country. Any sheet may use them."""
from __future__ import annotations

from charts import marks
from charts.hand import INK, Hand, Path, Spot, beside, curve, ring


def ink(h: Hand, path: Path, wide: float = 3.4, press: float = .92, wobble: float = .8) -> None:
    h.stroke(path, wide, press, colour=INK, wobble=wobble, taper=.6)


def ends_off(path: Path, first: float, last: float) -> list[Spot]:
    """The same line, begun and ended this much short."""
    steps = curve(path)
    return steps[round(first):len(steps) - round(last)]


def inked_road(h: Hand, path: Path, apart: float = 9) -> None:
    middle = curve(path)
    for side in (-apart / 2, apart / 2):
        h.stroke(beside(middle, side), 3.2, .9, colour=INK, lifts=.4, taper=.7)


def dashes(h: Hand, path: Path) -> None:
    marks.dashed(h, path, 11, 8, 3.8)


def house(h: Hand, x: float, y: float, wide: float, high: float) -> None:
    """A gable with its walls. The point is the middle of its foot."""
    eave, half = y - high * .46, wide / 2
    h.fill([(x - half, eave), (x, y - high), (x + half, eave)], .42, colour=INK)
    ink(h, [(x - half - 2, eave + 1), (x, y - high), (x + half + 2, eave + 1)])
    ink(h, [(x - half + 1, eave), (x - half + 1, y - 1), (x + half - 1, y - 1), (x + half - 1, eave)], 3)


def smoke(h: Hand, x: float, y: float, high: float) -> None:
    marks.steam(h, x, y, high, 3.2, .8, 3.4)


def stones(h: Hand, x: float, y: float, lean: float = 0) -> None:
    """A small pile. The point is the middle of its foot."""
    for row, (wide, up) in enumerate(((11, 4), (8, 12), (5, 19))):
        h.fill(ring(x + lean * row, y - up, wide, 4.4), .3)
        ink(h, ring(x + lean * row, y - up, wide, 4.4, h.rng.random()), 3)
