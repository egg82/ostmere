"""The things on the sheet `whole_land`, one function for each ground item of maps.jsonl, by its id: small, in ink, with the burnt
stick for the ground itself. What lies on its second hide is in whole_land_cold.py."""
from __future__ import annotations

import math
import random

from charts import marks
from charts import whole_land_cold as cold
from charts.hand import INK, Colour, Hand, Path, curve, ring
from charts.inked import dashes, ends_off, house, ink, inked_road, smoke

NAMES = ((770, 560, 92, 17), (390, 640, 74, 17))
"""The names that are written from the first day, and the room each takes: the wood and the wet ground stand clear of them."""
POST, POST_ROOM = (655, 570), 27
ROAD_THROUGH = ((600, 725), (655, 570), (690, 410))
GREY: Colour = (122, 112, 104)


def home(h: Hand, path: Path) -> None:
    marks.stakes_round(h, 600, 754, 34, 17, 14, 11, open_top=.3)
    house(h, 586, 757, 20, 22)
    house(h, 613, 759, 20, 21)
    smoke(h, 589, 733, 30)
    smoke(h, 623, 736, 26)


def ridge(h: Hand, path: Path) -> None:
    marks.hill(h, [(652, 716), (682, 686), (716, 664), (748, 659), (778, 681), (798, 715)], 6)


def first_hill(h: Hand, path: Path) -> None:
    h.stroke(curve([(616, 677), (621, 664), (633, 658), (644, 664), (649, 677)]), 4.2, .92)


def _road_x(y: float) -> float:
    (ax, ay), (bx, by), (cx, cy) = ROAD_THROUGH
    return ax + (bx - ax) * (ay - y) / (ay - by) if y > by else bx + (cx - bx) * (by - y) / (by - cy)


def wood(h: Hand, path: Path) -> None:
    (left, top), (right, foot) = path
    y, row = foot - 3.0, 0
    while y > top + 20:
        far = (foot - y) / (foot - top)
        x = left + 6 + (row % 2) * 11 + h.rng.uniform(0, 8)
        while x < right - 4:
            low = y + h.rng.uniform(-6, 2)
            high = (27 - 7 * far) * h.rng.uniform(.8, 1.12)
            named = any(abs(x - nx) < half and ny - tall < low and low - high < ny + tall for nx, ny, half, tall in NAMES)
            posted = math.hypot(x - POST[0], (low - high / 2 - POST[1]) * 1.1) < POST_ROOM + 8
            if not named and not posted and abs(x - _road_x(low - high / 2)) > 13 and h.rng.random() > .05 + .2 * far:
                marks.trunk(h, x, low, high, 3.9 - .6 * far, .82 - .14 * far)
            x += h.rng.uniform(15, 27)
        y -= 26 - 4 * far
        row += 1


def post_road(h: Hand, path: Path) -> None:
    steps = curve(path)
    for part in ([s for s in steps if POST[1] + 19 < s[1] < 706], [s for s in steps if s[1] < POST[1] - 46]):
        inked_road(h, part, 8)


def _post(h: Hand, path: Path, smoking: bool) -> None:
    h.rng = random.Random("whole_land/post")   # the same ring and roof, with smoke and without
    (x, y), = path
    h.rub(x, y, 27, 23)
    marks.stakes_round(h, x, y + 9, 25, 12, 12, 11)
    house(h, x, y + 9, 24, 24)
    if smoking:
        smoke(h, x + 4, y - 17, 27)


def post(h: Hand, path: Path) -> None:
    _post(h, path, True)


def post_shut(h: Hand, path: Path) -> None:
    _post(h, path, False)


def house_hill(h: Hand, path: Path) -> None:
    line = curve([(653, 407), (664, 385), (679, 368), (692, 363), (706, 369), (719, 387), (728, 407)])
    h.stroke(line, 4.6, .92)
    house(h, 690, 365, 21, 25)
    ink(h, ring(711, 384, 5.5, 5.5), 2.8)
    h.fill([(706, 393), (717, 393), (717, 407), (706, 407)], .95, colour=INK)


def flats(h: Hand, path: Path) -> None:
    (left, top), (right, foot) = path
    y, row = top + 9.0, 0
    while y < foot - 4:
        x, last = left + (row % 3) * 9 + h.rng.uniform(4, 22), right - h.rng.uniform(3, 44)
        while x < last - 16:
            share = (x - left) / (right - left)
            end = min(last, x + h.rng.uniform(44, 62) - 30 * share)
            if not any(x < nx + half and end > nx - half and abs(y - ny) < tall for nx, ny, half, tall in NAMES):
                h.stroke([(x, y), ((x + end) / 2, y + 1.6), (end, y)], 3.7, .74, taper=.3)
            x = end + h.rng.uniform(11, 19)
        y += 17
        row += 1


def west_road(h: Hand, path: Path) -> None:
    h.trimmed = True
    steps = curve([(564, 750), (330, 742), (0, 755)])
    inked_road(h, steps[:44], 7)
    dashes(h, steps[52:])


def south_road(h: Hand, path: Path) -> None:
    h.trimmed = True
    dashes(h, [(606, 779), (613, 802), (625, 832)])


def flats_road(h: Hand, path: Path) -> None:
    inked_road(h, [(570, 712), (540, 697), (505, 686)], 7)
    for n in range(5):
        marks.stake(h, 528 + n * 10, 685 + n * 5, 13, 3.6)


def near_peg(h: Hand, path: Path) -> None:
    (x, y), = path
    h.rub(x, y - 4, 13, 20)
    marks.stake(h, x, y + 14, 42, 6)
    ink(h, curve([(x + 1, y - 21), (x - 9, y - 17), (x - 17, y - 3), (x - 29, y + 9), (x - 40, y + 6), (x - 46, y + 13)]), 3)


def causeway_begun(h: Hand, path: Path) -> None:
    dashes(h, ends_off(path, 14, 22))


def causeway(h: Hand, path: Path) -> None:
    for x, y in marks.along(path, 14):
        h.rub(x, y, 7, 7)
    inked_road(h, ends_off(path, 6, 8), 10)


def _tent(h: Hand, x: float, y: float) -> None:
    h.fill([(x - 12, y), (x, y - 19), (x + 12, y)], .34, colour=INK)
    ink(h, [(x - 13, y), (x + 1, y - 21)])
    ink(h, [(x - 1, y - 21), (x + 13, y)])
    ink(h, [(x, y - 14), (x, y - 1)], 3)


def _camp(h: Hand, x: float, y: float) -> None:
    _tent(h, x - 29, y + 12)
    _tent(h, x + 29, y + 14)
    for lean in (-1, 1):
        ink(h, [(x - lean * 8, y + 28), (x + lean * 8, y + 22)], 3.4)
    for dx, high in ((-4, 8), (0, 13), (4, 9)):
        h.stroke([(x + dx, y + 22), (x + dx * .6, y + 22 - high)], 3.4, .95, colour=marks.EMBER)


def _hole(h: Hand, x: float, y: float) -> None:
    mouth = [(x - 9, y), (x - 8, y - 9), (x, y - 14), (x + 8, y - 9), (x + 9, y)]
    h.fill(mouth, 1, colour=INK)
    ink(h, curve(mouth), 3.2)


def camp_near(h: Hand, path: Path) -> None:
    (x, y), = path
    h.rub(x, y, 52, 38)
    h.stroke(curve([(x - 45, y - 9), (x - 24, y - 32), (x, y - 41), (x + 25, y - 33), (x + 46, y - 8)]), 4.4, .92)
    _hole(h, x, y - 16)
    _camp(h, x, y)


def camp_far(h: Hand, path: Path) -> None:
    (x, y), = path
    h.stroke(curve([(x - 52, y - 1), (x - 20, y - 21), (x + 18, y - 36), (x + 50, y - 41)]), 4.4, .92)
    for dx, dy in ((-36, -4), (24, -26), (38, -28)):
        h.stroke([(x + dx, y + dy), (x + dx - 4, y + dy + 12)], 3, .6)
    _hole(h, x, y - 13)
    _camp(h, x, y)


def camp_road(h: Hand, path: Path) -> None:
    dashes(h, ends_off(path, 32, 36))


TOWERS = ((259, 58), (270, 44), (281, 71), (293, 53), (304, 64), (314, 42))


def city(h: Hand, path: Path) -> None:
    h.rub(296, 474, 64, 44)
    foot = 511
    for n, (x, high) in enumerate(TOWERS):
        half, low = 4 + n % 2, foot - (n % 3) * 3
        h.fill([(x - half, low), (x - half, low - high), (x + half, low - high), (x + half, low)], .3 + .16 * (n % 2), colour=INK)
        ink(h, [(x - half, low), (x - half, low - high + 5), (x, low - high - 3), (x + half, low - high + 5), (x + half, low)], 2.8, wobble=.4)
    for x, y, high in ((265, 478, 42), (287, 452, 25), (298, 468, 37), (310, 452, 24)):
        marks.steam(h, x, y, high, 2.8, .7, 2.6)
    h.rub(341, 494, 17, 17)
    for half, top in ((21, 466), (13, 476)):
        ink(h, curve([(341 - half, foot), (341 - half, top + half), (341, top), (341 + half, top + half), (341 + half, foot)]), 3.4)


def hill_lights(h: Hand, path: Path) -> None:
    h.stroke(curve([(62, 421), (80, 400), (103, 388), (128, 398), (148, 421)]), 3.8, .72)
    for n, x in enumerate((79, 92, 105, 118, 131)):
        y = 411 - (n % 2) * 2
        h.glow([(x, y), (x + 1, y)], 9, .7, marks.EMBER, 2.4)
        h.glow([(x, y), (x + 1, y)], 4.4, 1, marks.FLAME, .5)


def halt(h: Hand, path: Path) -> None:
    (x, y), = path
    h.rub(x, y - 1, 21, 15)
    house(h, x, y + 11, 28, 25)
    smoke(h, x - 13, y - 8, 26)


def gate_house(h: Hand, path: Path) -> None:
    (x, y), = path
    h.glow([(x, y - 2), (x, y + 2)], 20, .8, marks.EMBER, 5)
    pane = [(x - 5, y - 7), (x + 5, y - 7), (x + 5, y + 7), (x - 5, y + 7)]
    h.fill(pane, 1, colour=marks.FLAME)
    ink(h, [*pane, pane[0]], 2.8)


AROUND = ((610, 176), (700, 240), (820, 296), (884, 380), (890, 520), (884, 650), (856, 750), (760, 800), (600, 806), (420, 806), (240, 804),
          (110, 794), (66, 700), (60, 560), (66, 420), (60, 280), (70, 150), (120, 70), (210, 40))
"""Outside the furthest the Rim can come, from the cliff round to the cliff."""


def dunes(h: Hand, path: Path) -> None:
    line = curve(AROUND)
    at = 0.0
    while at < len(line) - 1:
        x, y = line[int(at)]
        half, high = h.rng.uniform(17, 25), h.rng.uniform(8, 12)
        h.stroke(curve([(x - half, y + 3), (x - half * .3, y - high + 3), (x + half * .35, y - high * .7 + 3), (x + half, y + 4)]), 4, .85, colour=GREY)
        h.stroke([(x + half * .3, y - high * .4 + 3), (x + half * .7, y + 5)], 3, .5, colour=GREY)
        at += h.rng.uniform(38, 47)


ITEMS = {
    "home": home, "ridge": ridge, "first_hill": first_hill, "wood": wood, "post_road": post_road, "post": post, "post_shut": post_shut,
    "house_hill": house_hill, "flats": flats, "west_road": west_road, "south_road": south_road, "flats_road": flats_road,
    "near_peg": near_peg, "causeway_begun": causeway_begun, "causeway": causeway, "camp_near": camp_near, "camp_far": camp_far,
    "camp_road": camp_road, "city": city, "hill_lights": hill_lights, "cold_sheet": cold.cold_sheet, "cold_line": cold.cold_line,
    "cold_road": cold.cold_road, "footings": cold.footings, "lamp_house": cold.lamp_house, "hollow_road": cold.hollow_road,
    "scarps": cold.scarps, "herd": cold.herd, "cross_gully": cold.cross_gully, "cross_ring": cold.cross_ring,
    "cross_rocks": cold.cross_rocks, "searched_low": cold.searched, "searched_split": cold.searched, "searched_tall": cold.searched,
    "searched_capped": cold.searched, "leaning": cold.leaning, "halt": halt, "wool": cold.wool, "stop": cold.stop,
    "gate_house": gate_house, "dunes": dunes,
}
