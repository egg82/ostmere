"""The things on the sheet `waystation_map`, one function for each ground item of maps.jsonl, by its id. It is copied off a wall:
the lines are thin and sure. The fifth hide has the other four on it again, made small."""
from __future__ import annotations

import math
from collections.abc import Callable

from PIL import Image

from charts.hand import Hand, Path, Spot, curve
from charts.hide import PALE, hide, narrow

HIDES = ((2, 0, 238, 596), (242, 0, 478, 596), (482, 0, 718, 596), (722, 0, 958, 596), (0, 602, 960, 832))
"""Four side by side and one along the foot."""
LINE = 3.8


def five(size: tuple[int, int], seed: str) -> Image.Image:
    out = Image.new("RGBA", size)
    for n, (left, top, right, foot) in enumerate(HIDES, 1):
        out.paste(hide((right - left, foot - top), f"{seed}/{n}", PALE, narrow), (left, top))
    return out


def sure(h: Hand, path: Path, wide: float = LINE) -> None:
    h.stroke(path, wide, .96, wobble=.45, taper=.8)


def edges(h: Hand, path: Path) -> None:
    """Dark where each was cut."""
    h.trimmed = True
    for left, top, right, foot in HIDES:
        for a, b in (((left, top + 5), (right, top + 5)), ((right - 5, top), (right - 5, foot)),
                     ((right, foot - 5), (left, foot - 5)), ((left + 5, foot), (left + 5, top))):
            h.stroke([a, b], 6, .8, lifts=.4, taper=1)


def tick(h: Hand, x: float, y: float, size: float = 9) -> None:
    """A mark on the line: a small square stood on its corner."""
    corners = [(x, y - size), (x + size, y), (x, y + size), (x - size, y)]
    h.fill(corners, .95)
    sure(h, [*corners, corners[0]], 3)


def dots(h: Hand, x: float, y: float, wide: float, high: float, apart: float, size: float) -> None:
    """Close dots, thinner toward the edge of the patch."""
    rows = int(high / apart)
    for row in range(-rows, rows + 1):
        reach = wide * math.sqrt(1 - (row / (rows + .6)) ** 2)
        at = -reach + (row % 2) * apart / 2
        while at <= reach:
            dx, dy = x + at + h.rng.uniform(-1.5, 1.5), y + row * apart + h.rng.uniform(-1.5, 1.5)
            h.stroke([(dx, dy), (dx + 1, dy + .6)], size, .95, taper=1)
            at += apart


def stream(h: Hand, x: float, y: float, long: float, sway: float) -> None:
    sure(h, curve([(x + sway * (-1) ** n, y + long * n / 5) for n in range(6)]), 3.4)


def road(h: Hand, path: Path) -> None:
    h.trimmed = True
    sure(h, curve(path))


def _between(path: Path, share: float) -> Spot:
    (ax, ay), (bx, by) = path[0], path[-1]
    return ax + (bx - ax) * share, ay + (by - ay) * share


def road_with(*shares: float) -> Callable[[Hand, Path], None]:
    """The line, and its marks this far along it."""
    def run(h: Hand, path: Path) -> None:
        road(h, path)
        for share in shares:
            tick(h, *_between(path, share))
    return run


def one_camp(h: Hand, path: Path) -> None:
    (x, y), = path
    h.stroke([(x - 1, y), (x + 1, y)], 10, 1, taper=1)
    stream(h, x - 24, y - 58, 60, 5)


def trunks(h: Hand, path: Path) -> None:
    for n, x in enumerate((95, 104, 112, 120, 127)):
        y = 474 - (x - 108) / 3
        sure(h, [(x, y + 15 + n % 2 * 4), (x + h.rng.uniform(-1, 1), y - 17 - n % 3 * 3)], 3.6)


def one_house(h: Hand, path: Path) -> None:
    (x, low), (_, top) = path
    sure(h, [(x, low), (x, top)])
    _gable(h, x, top, 13)


def _gable(h: Hand, x: float, y: float, half: float) -> None:
    sure(h, [(x - half, y), (x, y - half * 1.7), (x + half, y), (x - half, y)])


def warm(h: Hand, path: Path) -> None:
    (x, y), = path
    dots(h, x, y, 50, 34, 11, 4.6)


def ring_of(h: Hand, x: float, y: float, wide: float, high: float, many: int, size: float) -> None:
    for n in range(many):
        turn = math.tau * (n + .5) / many
        mx, my = x + wide * math.sin(turn), y - high * math.cos(turn)
        sure(h, [(mx, my + size), (mx + h.rng.uniform(-.8, .8), my - size)], 4.4)


def four_ring(h: Hand, path: Path) -> None:
    ring_of(h, 850, 115, 66, 60, 14, 7)


def five_road(h: Hand, path: Path) -> None:
    def small(x: float, y: float) -> Spot:
        return 46 + x * .84, 625 + y * .2
    h.trimmed = True
    sure(h, curve([small(0, 510), small(240, 430), small(480, 360), small(720, 300), small(960, 240), (960, 663)]), 3.6)
    x, y = small(55, 480)
    h.stroke([(x - 1, y - 8), (x + 1, y - 8)], 7, 1, taper=1)
    stream(h, x - 15, y - 34, 26, 3)
    for tx in (95, 111, 127):
        x, y = small(tx, 470)
        sure(h, [(x, y + 8), (x, y - 9)], 3.2)
    x, y = small(185, 449)
    sure(h, [(x, y), (x, y - 24)], 3.4)
    _gable(h, x, y - 24, 7)
    for mx, my in ((360, 395), (600, 330), (825, 274), (865, 264)):
        tick(h, *small(mx, my), 5.5)
    for wx, wy in ((370, 240), (610, 150)):
        dots(h, *small(wx, wy), 24, 11, 8, 3.6)
    ring_of(h, *small(850, 115), 25, 14, 10, 2.6)


ITEMS = {
    "edges": edges, "one_road": road, "one_camp": one_camp, "one_trunks": trunks, "one_house": one_house, "two_road": road_with(.5),
    "two_warm": warm, "three_road": road_with(.5), "three_warm": warm, "four_road": road_with(.44, .6), "four_ring": four_ring,
    "five_road": five_road,
}
