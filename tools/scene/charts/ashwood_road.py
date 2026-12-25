"""The things on the sheet `ashwood_road`, one function for each ground item of maps.jsonl, by its id."""
from __future__ import annotations

from charts import marks
from charts.hand import Colour, Hand, Path, curve, ring

ROAD_X = 470
NAME = (620, 330, 88, 15)
"""Where the wood's own name is written, which comes with the trunks: they stand clear of it."""
CROSSES = ((408, 456), (428, 540))
"""Where `prints` may stand: no rag is drawn over it."""
SLATE: Colour = (74, 86, 98)
SLATE_LIT: Colour = (142, 154, 162)
SLATE_DARK: Colour = (44, 38, 34)
GREY: Colour = (104, 98, 92)


def seam(h: Hand, path: Path) -> None:
    h.glow(path, 15, .5, marks.EMBER, 5)
    h.glow(path, 6, .95, (238, 150, 58), 1.2)
    h.glow(path, 2.8, 1, marks.FLAME, .5)


def seam_dead(h: Hand, path: Path) -> None:
    h.stroke(path, 5, .74, colour=GREY, wobble=.4, taper=1)


def home(h: Hand, path: Path) -> None:
    marks.stakes_round(h, 470, 709, 42, 20, 15, 12, open_top=.3)
    marks.roof(h, 453, 714, 26, 30)
    marks.roof(h, 487, 716, 24, 26)


def road(h: Hand, path: Path) -> None:
    marks.road(h, path)


def bog(h: Hand, path: Path) -> None:
    for row in range(6):
        y, x = 549 + row * 13.4, 288 + (row % 2) * 19 + h.rng.uniform(0, 8)
        while x < 358:
            end = min(379, x + h.rng.uniform(24, 36))
            h.stroke([(x, y), ((x + end) / 2, y + 1.6), (end, y)], 4.2, .8, taper=.3)
            x = end + h.rng.uniform(10, 17)
    for x, y in ((300, 546), (309, 548), (364, 547)):
        lean, high = h.rng.uniform(-8, 6), h.rng.uniform(19, 29)
        h.stroke(curve([(x, y), (x + lean * .3, y - high * .6), (x + lean, y - high)]), 3, .9)
        h.stroke([(x + lean * .8, y - high * .82), (x + lean * 1.1, y - high - 5)], 5.4, .95)


def bridge(h: Hand, path: Path) -> None:
    (x, y), = path
    for off in (-6, 6):
        mx, my = x + off * .74, y - off * .67
        h.stroke([(mx - 9, my - 10), (mx + 9, my + 10)], 5.4, .95, taper=.8)


def stakes(h: Hand, path: Path) -> None:
    for x, y in marks.along(path, 36):
        if any(abs(x - cx) < 22 and -8 < y - cy < 36 for cx, cy in CROSSES):
            continue
        marks.stake(h, x - 5, y, 22)
        marks.rag(h, x - 5, y - 22)


def off_road(h: Hand, path: Path) -> None:
    (x, y), = path
    marks.stake(h, x, y + 10, 21, 5)


def hill_eyes(h: Hand, path: Path) -> None:
    marks.hill(h, [(508, 561), (520, 537), (545, 517), (566, 513), (590, 518), (612, 538), (622, 561)])
    for x in (549, 581):
        h.fill(ring(x, 511, 9, 9), .3)
        h.stroke(ring(x, 511, 9, 9, .3), 4, .95)
        h.stroke([(x, 511), (x + 1, 512)], 6, 1, taper=1)


def hill_tall(h: Hand, path: Path) -> None:
    marks.hill(h, [(514, 561), (517, 528), (525, 505), (546, 495), (567, 494), (588, 496), (606, 506), (613, 530), (616, 561)], 4)
    for x in (542, 562, 582):
        h.stroke([(x - 6, 517), (x + 6, 504)], 3.8, .75)


def prints(h: Hand, path: Path) -> None:
    (x, y), = path
    marks.cross(h, x, y)


def prints_way(h: Hand, path: Path) -> None:
    prints(h, path)
    (x, y), = path
    h.stroke(curve([(x - 15, y - 17), (x - 27, y - 37), (x - 46, y - 54)]), 4.6, .92, taper=.7)
    for dx, dy in ((15, 2), (3, 15)):
        h.stroke([(x - 47, y - 55), (x - 47 + dx, y - 55 + dy)], 4.6, .92, taper=.6)


def trunks(h: Hand, path: Path) -> None:
    y, row = 402.0, 0
    while y > 178:
        far = (402 - y) / 230   # 0 at the near edge of the wood, 1 at the top
        high, wide, press = 44 - 19 * far, 5.2 - 1.9 * far, .8 - .2 * far
        x = 258 + (row % 2) * 17 + h.rng.uniform(0, 10)
        while x < 714:
            foot = y + h.rng.uniform(-9, 9 if row else 0)
            nx, ny, half, low = NAME
            clear = abs(x - ROAD_X) > 21 and not (abs(x - nx) < half and ny - low < foot and foot - high < ny + low)
            if clear and h.rng.random() > .06 + .3 * far:
                marks.trunk(h, x, foot, high * h.rng.uniform(.8, 1.12), wide, press)
            x += h.rng.uniform(17, 33) + 9 * far
        y -= 33 - 6 * far
        row += 1


def cache_ring(h: Hand, path: Path) -> None:
    (x, y), = path
    h.stroke(ring(x, y, 11, 10, .1), 4.8, .95)


def warm_one(h: Hand, path: Path) -> None:
    (x, y), = path
    h.rub(x, y - 9, 21, 27)
    marks.warm_ring(h, x, y, 14, 16)


def warm_two(h: Hand, path: Path) -> None:
    (x, y), = path
    h.rub(x, y - 11, 29, 36)
    marks.warm_ring(h, x, y, 21, 20)


DRAGS = ((253, 268), (256, 342), (292, 404), (372, 412), (446, 372), (430, 262))


def _drags(h: Hand, first: list[tuple[int, int]]) -> None:
    for path in (first, *([spot] for spot in DRAGS)):
        (x, y), (tx, ty) = path[-1], (365, 320)
        far = ((x - tx) ** 2 + (y - ty) ** 2) ** .5
        end = (tx + (x - tx) / far * 17, ty + (y - ty) / far * 14)
        middle = ((x + end[0]) / 2 + h.rng.uniform(-6, 6), (y + end[1]) / 2 + h.rng.uniform(-6, 6))
        h.stroke(curve([*path, middle, end]), 3.3, .8, lifts=.8, taper=.6)


def drag_home(h: Hand, path: Path) -> None:
    _drags(h, [(462, 664), (412, 640), (366, 560), (358, 440)])


def drag_north(h: Hand, path: Path) -> None:
    _drags(h, [(402, 24), (396, 120), (380, 220)])


def ruled(h: Hand, path: Path) -> None:
    marks.ruled(h, path)


def bend_light(h: Hand, path: Path) -> None:
    (x, y), = path
    h.rub(x, y, 9, 11)
    h.glow([(x, y - 1), (x, y + 2)], 20, .75, marks.EMBER, 6)
    h.fill([(x - 5, y - 6), (x + 5, y - 6), (x + 6, y + 8), (x - 6, y + 8)], 1, colour=marks.FLAME)
    h.stroke([(x - 6, y - 7), (x + 6, y - 7), (x + 7, y + 9), (x - 7, y + 9), (x - 6, y - 7)], 3.4, .95, wobble=.4, taper=1)
    h.stroke(ring(x, y - 11, 4, 4), 2.8, .9, wobble=.3)
    marks.rays(h, x, y, 15, 9, [(-1, 0), (1, 0), (-1, -.9), (1, -.9), (-1, .9), (1, .9)])


def pebble(h: Hand, path: Path) -> None:
    """The one thing here that isn't drawn: it lies on the hide, and is lit as the hall is."""
    (x, y), = path
    h.glow([(x - 8, y + 9), (x + 12, y + 9)], 13, .7, SLATE_DARK, 3)
    h.glow(ring(x, y, 5, 2), 24, 1, SLATE, .7)
    h.glow([(x - 5, y - 6), (x + 3, y - 7)], 6, .85, SLATE_LIT, 1.8)
    h.glow([(x - 9, y + 4), (x + 2, y - 1), (x + 11, y - 3)], 1.6, .5, SLATE_LIT, .5)


def smoke(h: Hand, path: Path) -> None:
    (x, y), = path
    h.rub(x, y - 18, 17, 34)
    h.stroke(ring(x, y, 11, 9, .2), 4.6, .92)
    marks.steam(h, x, y - 12, 44, 4, .85, 6)


def way(h: Hand, path: Path) -> None:
    marks.dashed(h, path)


def _post(h: Hand, path: Path, roofed: bool) -> None:
    (x, y), = path
    h.rub(x, y - 4, 33, 27)
    if roofed:
        marks.stakes_round(h, x, y + 9, 27, 14, 12, 14)
        marks.roof(h, x, y + 11, 26, 25)
    else:
        marks.stakes_round(h, x, y + 9, 25, 13, 11, 15)


def post_stakes(h: Hand, path: Path) -> None:
    _post(h, path, False)


def post_roof(h: Hand, path: Path) -> None:
    _post(h, path, True)


def left_by(h: Hand, path: Path) -> None:
    (x, y), = path
    h.rub(x, y, 27, 17)
    marks.lying(h, x, y)


HILL = [(417, 157), (430, 134), (449, 113), (470, 106), (490, 112), (509, 131), (523, 157)]


def _far_hill(h: Hand) -> None:
    h.rub(470, 126, 50, 32)
    marks.hill(h, HILL, 0)


def steam(h: Hand, path: Path) -> None:
    _far_hill(h)
    marks.steam(h, 470, 100, 38, 4, .8, 5)


def hill_house(h: Hand, path: Path) -> None:
    for x, high in ((455, 25), (486, 28)):
        marks.steam(h, x, 90, high, 3.4, .66, 4)
    _far_hill(h)
    marks.roof(h, 470, 107, 28, 32)


def house_light(h: Hand, path: Path) -> None:
    (x, y), = path
    h.glow([(x, y - 1), (x, y + 2)], 18, .8, marks.EMBER, 5)
    h.fill([(x - 5, y - 5), (x + 5, y - 5), (x + 5, y + 6), (x - 5, y + 6)], 1, colour=marks.FLAME)
    marks.rays(h, x, y, 20, 9, [(-1, .1), (1, .1), (-1, -.7), (1, -.7)])


def lift_wheel(h: Hand, path: Path) -> None:
    (x, y), = path
    h.rub(x, y, 13, 18)
    h.stroke(ring(x, y - 7, 8, 8), 3.6, .95, wobble=.4)
    for dx, dy in ((8, 0), (0, 8)):
        h.stroke([(x - dx, y - 7 - dy), (x + dx, y - 7 + dy)], 2.4, .8, wobble=.2)
    h.fill([(x - 6, y + 4), (x + 6, y + 4), (x + 6, y + 18), (x - 6, y + 18)], .85)
    h.stroke([(x - 7, y + 18), (x - 7, y + 4), (x + 7, y + 4), (x + 7, y + 18)], 3.2, .95, wobble=.3)


ITEMS = {
    "seam": seam, "seam_dead": seam_dead, "home": home, "road_round": road, "road_through": road, "road_true": road, "bog": bog,
    "bridge": bridge, "stakes": stakes, "off_road": off_road, "hill_eyes": hill_eyes, "hill_tall": hill_tall, "prints_way": prints_way,
    "prints": prints, "trunks": trunks, "cache_ring": cache_ring, "warm_one": warm_one, "drag_home": drag_home, "drag_north": drag_north,
    "warm_two": warm_two, "old_road_wood": ruled, "old_road_under": ruled, "old_road_hill": ruled, "bend_light": bend_light,
    "pebble": pebble, "smoke": smoke, "way_elk": way, "way_patch": way, "post_stakes": post_stakes, "post_roof": post_roof,
    "left_by_road": left_by, "left_by_ring": left_by, "steam": steam, "hill_house": hill_house, "house_light": house_light,
    "lift_wheel": lift_wheel,
}
