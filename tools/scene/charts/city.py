"""The things on the sheet `city`, one function for each ground item of maps.jsonl, by its id: old ink on old paper, the streets as
two lines and the houses as blocks, and red chalk over them."""
from __future__ import annotations

import math
from collections.abc import Callable

from charts import marks
from charts.hand import FADED, INK, Colour, Hand, Path, Spot, beside, curve, ring, walk

CHALK: Colour = (170, 48, 34)
APART = 11
ROW: tuple[Spot, ...] = ((144, 453), (144, 478), (144, 503), (144, 528), (144, 573), (144, 629))
"""The small squares by the water, by the middle of each. The quay's name is written between the last two."""
BASINS = tuple((x, y) for x in (425, 472, 520) for y in (480, 562))


WARM: dict[str, tuple[Path, float]] = {
    "stamp": ([(546, 430), (564, 256)], 44), "water": ([(382, 470), (256, 432)], 34),
    "lens": ([(396, 338), (310, 323), (232, 310)], 32), "row": ([(142, 444), (142, 637)], 42)}
"""Each warm street's red chalk: the line it is rubbed along, and how wide. The quay row's is lifted for its name."""


def line(h: Hand, path: Path, wide: float = 3.4, colour: Colour = FADED, wobble: float = .7) -> None:
    h.stroke(path, wide, .9, colour=colour, wobble=wobble, taper=.75)


def block(h: Hand, corners: Path, dark: float = .3, colour: Colour = FADED) -> None:
    h.fill(corners, dark, colour=colour)
    line(h, [*corners, corners[0]], colour=colour)


def upright(left: float, top: float, right: float, foot: float) -> list[Spot]:
    return [(left, foot), (left, top), (right, top), (right, foot)]


def door(h: Hand, x: float, foot: float, wide: float = 7, high: float = 11) -> None:
    h.fill([(x - wide / 2, foot), (x - wide / 2, foot - high), (x + wide / 2, foot - high), (x + wide / 2, foot)], 1, colour=FADED)


def street(h: Hand, path: Path, wide: float = 3.2, colour: Colour = FADED) -> None:
    """What was there before is cleared from under it."""
    middle = curve(path)
    for x, y in marks.along(middle, 5):
        h.rub(x, y, APART / 2 - 1, APART / 2 - 1)
    for side in (-APART / 2, APART / 2):
        h.stroke(beside(middle, side), wide, .9, colour=colour, lifts=.3, taper=.75)


def along(path: Path, start: float, end: float, near: float, far: float) -> list[Spot]:
    """A block's four corners beside a line: from `start` to `end` along it, and from `near` to `far` to its right."""
    steps = curve(path)
    a, b = round(start * (len(steps) - 1)), round(end * (len(steps) - 1))
    (ax, ay), (bx, by) = steps[a], steps[b]
    long = math.hypot(bx - ax, by - ay)
    dx, dy = -(by - ay) / long, (bx - ax) / long
    return [(ax + dx * near, ay + dy * near), (ax + dx * far, ay + dy * far), (bx + dx * far, by + dy * far), (bx + dx * near, by + dy * near)]


def chalk(h: Hand, path: Path, wide: float) -> None:
    """Rubbed to and fro across the line with the side of the stick."""
    steps, side = marks.along(curve(path), 6), 1
    turns: list[Spot] = []
    for n, (x, y) in enumerate(steps):
        (ax, ay), (bx, by) = steps[max(0, n - 1)], steps[min(len(steps) - 1, n + 1)]
        long, off = math.hypot(bx - ax, by - ay), side * wide / 2 * h.rng.uniform(.8, 1.1)
        turns.append((x - (by - ay) / long * off, y + (bx - ax) / long * off))
        side = -side
    h.stroke(turns, 9, .66, colour=CHALK, taper=.8)


def water(h: Hand, path: Path) -> None:
    (left, top), (right, foot) = path
    for row, y in enumerate(range(round(top) + 8, round(foot) - 12, 13)):
        x = left + 26 + (row % 2) * 19 + h.rng.uniform(0, 12)
        while x < right - 40:
            end = x + h.rng.uniform(24, 44)
            if end < 524 or x > 556:
                h.stroke([(x, y), ((x + end) / 2, y + 1.4), (end, y)], 3.1, .8, colour=FADED, taper=.4)
            x = end + h.rng.uniform(15, 27)


def causeway_end(h: Hand, path: Path) -> None:
    h.trimmed = True
    middle = curve(path)
    for side in (-7, 7):
        h.stroke(beside(middle, side), 3.8, .95, colour=FADED, taper=.8)


TOWERS = ((401, 34), (432, 50), (463, 41), (493, 54), (524, 45), (556, 51), (587, 24), (618, 23), (650, 40), (680, 53), (711, 37), (742, 48),
          (773, 28), (804, 52), (835, 43))
"""The middle of each, and how tall. The lanes between them are all about as wide: one of them turns out to be the way in."""


def towers(h: Hand, path: Path) -> None:
    (left, _), (_, foot) = path
    foot -= 2
    block(h, upright(left + 2, foot - 21, left + 34, foot), .16)
    h.stroke([(left - 1, foot - 5), (left + 37, foot - 16)], 5, 1, colour=FADED, taper=.9)
    for n, (x, high) in enumerate(TOWERS):
        half = 7.5 + n % 2 * .6
        block(h, upright(x - half, foot - high, x + half, foot), (.3, .46, .22)[n % 3])


def way_in(h: Hand, path: Path) -> None:
    street(h, path)


def square(h: Hand, path: Path) -> None:
    (left, top), (right, foot) = path
    line(h, [(534, foot - 2), (left + 2, foot - 2), (left + 2, top + 2), (right - 2, top + 2), (right - 2, foot - 2), (546, foot - 2)], 3.6)
    for x, y in BASINS:
        basin(h, x, y)


def basin(h: Hand, x: float, y: float) -> None:
    line(h, ring(x, y, 12, 9.5, h.rng.random()), 3.2)
    h.fill(ring(x, y, 3, 2.4), .9, colour=FADED)


def road_office(h: Hand, path: Path) -> None:
    (left, _), (right, foot) = path
    middle = (left + right) / 2
    for a, b, high in ((left + 2, middle - 2, 42), (middle + 3, right - 3, 48)):
        block(h, upright(a, foot - high, b, foot - 2), .3)
        door(h, (a + b) / 2, foot - 2, 8, 14)


def spout(h: Hand, path: Path) -> None:
    (x, y), = path
    h.rub(x, y, 13, 11)
    h.rub(x + 28, y + 6, 14, 10)
    line(h, ring(x, y, 12, 9.5, .2), 3.4, INK)
    h.fill(ring(x, y, 3, 2.4), .9, colour=INK)
    for n, (long, drop) in enumerate(((34, 0), (40, 9), (36, 18))):
        run = [(x + 13 - n * 2 + long * t / 12, y - 3 + drop + t * .3 + 2.4 * math.sin(t * .95 + n * .4)) for t in range(13)]
        h.stroke(run, 3, .95, colour=INK, wobble=.3)


def stamp_street(h: Hand, path: Path) -> None:
    street(h, path)
    for start, end in ((.05, .24), (.28, .5), (.54, .72), (.76, .98)):
        block(h, along(path, start, end, -9, -29), h.rng.choice((.2, .3, .4)))
    x, y = path[-1]
    h.fill(upright(x + 13, y + 1, x + 24, y + 27), 1, colour=FADED)
    line(h, upright(x + 8, y - 5, x + 29, y + 28), 3.6)


def stamp_warm(h: Hand, path: Path) -> None:
    chalk(h, *WARM["stamp"])


def gate_road(h: Hand, path: Path) -> None:
    x, foot = path[-1][0], path[-1][1] - 2
    street(h, [*path[:-1], (x - 14, 588)])
    h.rub(x, foot - 26, 38, 24)
    for side in (-1, 1):
        block(h, upright(x + side * 31 - 10, foot - 62, x + side * 31 + 10, foot), .42)
    block(h, upright(x - 21, foot - 50, x + 21, foot - 34), .3)
    line(h, curve([(x - 18, foot), (x - 17, foot - 18), (x, foot - 31), (x + 17, foot - 18), (x + 18, foot)]), 3.8)


def near_street(h: Hand, path: Path) -> None:
    way = [(634, 743), (634, 728), (635, 706), (646, 678), (667, 658), (692, 648)]
    street(h, way)
    for left, top, right, foot in ((562, 640, 583, 668), (589, 634, 611, 661), (617, 624, 641, 650), (668, 670, 688, 687), (693, 662, 711, 684)):
        h.rub((left + right) / 2, (top + foot) / 2, (right - left) / 2 - 2, (foot - top) / 2 - 2)
        block(h, upright(left, top, right, foot), .22)


def tallyhouse(h: Hand, path: Path) -> None:
    (left, top), (right, foot) = path
    block(h, upright(left + 3, top + 4, right - 3, foot - 2), .2)
    line(h, upright(left + 10, top + 11, right - 10, foot - 2), 3)
    door(h, left + 28, foot - 2, 12, 21)


def stacks(h: Hand, path: Path) -> None:
    (x, y), = path
    h.rub(x + 4, y, 30, 25)
    line(h, [(x - 24, y - 20), (x + 30, y - 20), (x + 30, y + 21)], 3.2, INK)
    down = [(x - 24, y - 20)]
    for n in range(5):
        down += [(x - 24 + n * 11, y - 12 + n * 8), (x - 13 + n * 11, y - 12 + n * 8)]
    line(h, down, 3.8, INK)
    for n in range(4):
        px, py = x - 13 + n * 11, y - 12 + n * 8
        h.fill([(px, py), (px, y - 18), (x + 28, y - 18), (x + 28, py)], .16 + .16 * n, colour=INK)


def water_street(h: Hand, path: Path) -> None:
    street(h, [(390, 472), (250, 430)])
    long = along([(390, 472), (250, 430)], .08, .74, 10, 31)
    h.rub(sum(x for x, _ in long) / 4, sum(y for _, y in long) / 4, 30, 6)
    block(h, long, .34)


def water_warm(h: Hand, path: Path) -> None:
    chalk(h, *WARM["water"])


def lens_street(h: Hand, path: Path) -> None:
    street(h, [(420, 440), (416, 385), (404, 345), (380, 334), (310, 324), (230, 310)], 5, INK)
    outer, inner = upright(240, 326, 310, 378), upright(256, 341, 294, 364)
    h.fill([*outer, outer[0], inner[0], *reversed(inner), outer[0]], .6, colour=INK)
    for corners in (outer, inner):
        line(h, [*corners, corners[0]], 4, INK)


def lens_warm(h: Hand, path: Path) -> None:
    chalk(h, *WARM["lens"])


def quay(h: Hand, path: Path) -> None:
    line(h, curve([(110, 440), (119, 495), (116, 540), (94, 574), (84, 583)]), 5.2, wobble=1)   # its name is written under the end
    for n in range(4):
        x, y = 117 - n * 9, 500 + n * 7
        line(h, [(x, y), (x - 9, y), (x - 9, y + 6)], 3.2)
    for x, y, long in ((66, 458, 28), (44, 484, 32), (52, 511, 20), (38, 548, 28), (46, 574, 24)):
        h.stroke([(x, y), (x + long, y + .6)], 3, .8, colour=FADED, taper=.4)
    for x, y in ROW:
        block(h, upright(x - 9, y - 8, x + 9, y + 8), .1)


def quay_street(h: Hand, path: Path) -> None:
    street(h, [(390, 536), (260, 545), (123, 552)])


def row_warm(h: Hand, path: Path) -> None:
    (top, foot), wide = WARM["row"]
    chalk(h, [top, (top[0], 580)], wide)
    chalk(h, [(top[0], 621), foot], wide)


def row_burned(h: Hand, path: Path) -> None:
    for x, y in ROW:
        corners = [(px + h.rng.uniform(-1.5, 1.5), py + h.rng.uniform(-1, 1)) for px, py in upright(x - 10, y - 9, x + 10, y + 9)]
        h.fill(corners, 1, colour=INK)
        h.stroke([(x - 11, y + 5), (x + 11, y - 6)], 6, .95, colour=INK)


def round_it(h: Hand, street: str) -> None:
    """A dotted line all round one street's red chalk, 25 px outside it."""
    way, wide = WARM[street]
    middle, half, clear = curve(way), wide / 2, 25
    ends: list[list[Spot]] = []
    for (x, y), (ax, ay) in ((middle[-1], middle[-5]), (middle[0], middle[4])):
        out = math.atan2(y - ay, x - ax)
        end: list[Spot] = []
        for corner, start in ((out - math.pi / 2, out - math.pi / 2), (out + math.pi / 2, out)):
            cx, cy = x + half * math.cos(corner), y + half * math.sin(corner)
            end += [(cx + clear * math.cos(a), cy + clear * math.sin(a)) for a in (start + math.pi / 2 * n / 8 for n in range(9))]
        ends.append(end)
    loop = [*beside(middle, -half - clear), *ends[0], *reversed(beside(middle, half + clear)), *ends[1]]
    for x, y in marks.along(walk([*loop, loop[0]]), 12):
        h.stroke([(x - 1, y), (x + 1, y)], 5.6, .95, colour=INK, wobble=0, taper=1)


def steam(street: str) -> Callable[[Hand, Path], None]:
    def drawn(h: Hand, path: Path) -> None:
        round_it(h, street)
    return drawn


def north_line(h: Hand, path: Path) -> None:
    h.trimmed = True
    h.stroke(path, 3.6, .95, colour=INK, wobble=0, taper=1)


def north_gate(h: Hand, path: Path) -> None:
    (left, top), (right, foot) = path
    for x in (left + 6, right - 6):
        block(h, upright(x - 5, top + 6, x + 5, foot - 2), .5)
    line(h, [(left - 1, top + 5), (right + 1, top + 5)], 5)


ITEMS = {
    "water": water, "causeway_end": causeway_end, "towers": towers, "way_in": way_in, "square": square, "road_office": road_office,
    "spout": spout, "stamp_street": stamp_street, "stamp_warm": stamp_warm, "gate_road": gate_road, "near_street": near_street,
    "tallyhouse": tallyhouse, "stacks": stacks, "water_street": water_street, "water_warm": water_warm, "lens_street": lens_street,
    "lens_warm": lens_warm, "quay": quay, "quay_street": quay_street, "row_warm": row_warm, "row_burned": row_burned,
    **{f"steam_{street}": steam(street) for street in WARM},
    "north_line": north_line, "north_gate": north_gate,
}
