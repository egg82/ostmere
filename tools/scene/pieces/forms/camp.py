"""The first camp's small things, put together from the packs' own stones, sticks, flames and stakes, all seen from the height
that people are. `snare` is a step for a recipe, at the packs' 1x; the rest are at the scene's scale."""
from __future__ import annotations

import math
import random

from PIL import Image

from draw import kit
from pieces.ops import flip, mul, recolour, size, trim
from pieces.recipe import drawing

ROCKS = "tf_ashlands/1x/tf_B_ashlands_1.png"
OUTSIDE = "TimeFantasy_TILES_6.24.17/TILESETS/outside.png"
CAVES = "cavesandmines_TFcolor_update_8.24/_tfrecolor_8.24/master_cavesmines.png"
FARM = "tf_farmandfort/ff_master_tile_sheet.png"
STONES = ((3, 38, 17, 46), (24, 42, 33, 48), (24, 42, 33, 48))
"""A flat stone, and the small one twice as often."""
KINDLING, STICK = (130, 324, 143, 333), (116, 323, 121, 333)
FLAMES = {"big": (176, 368, 194, 386), "small": (243, 372, 256, 386)}
STAKE = (515, 50, 527, 66)
SHADOW = (24, 24, 28, 120)

type Spot = tuple[int, int]


def _cut(sheet: str, box: tuple[int, int, int, int]) -> Image.Image:
    return trim(kit.load(sheet).crop(box))


def _put(out: Image.Image, img: Image.Image, middle: float, foot: float) -> None:
    out.alpha_composite(img, (max(0, round(middle - img.width / 2)), max(0, round(foot - img.height))))


def _shade(out: Image.Image, box: tuple[int, int, int, int]) -> None:
    left, top, right, bottom = box
    for x in range(left, right):
        for y in range(top, bottom):
            if math.hypot((x + 0.5 - (left + right) / 2) / (right - left), (y + 0.5 - (top + bottom) / 2) / (bottom - top)) <= 0.5:
                out.putpixel((x, y), SHADOW)


def _ring(room: Spot, middle: Spot, reach: Spot, count: int) -> tuple[Image.Image, Image.Image]:
    """Stones set close round a fire: those behind it, and those before it."""
    rng, rocks = random.Random(count), [mul(_cut(ROCKS, b), 1.0, 1.02, 1.08) for b in STONES]
    back, front = Image.new("RGBA", room), Image.new("RGBA", room)
    for turn in sorted((n / count for n in range(count)), key=lambda t: math.sin(math.tau * t)):
        rock = rocks[rng.randrange(3)]
        out = back if math.sin(math.tau * turn) < 0.2 else front
        _put(out, flip(rock) if rng.random() < 0.5 else rock, middle[0] + reach[0] * math.cos(math.tau * turn), middle[1] + reach[1] * math.sin(math.tau * turn) + 3)
    return back, front


def _wood(room: Spot, at: Spot, sticks: int, flames: str | None) -> Image.Image:
    """The pack's kindling, heaped, and its flames standing up out of it."""
    out, pile = Image.new("RGBA", room), _cut(OUTSIDE, KINDLING)
    x, y = at
    for n, (dx, dy) in enumerate(((0, -3), (-5, 0), (5, 0))[:sticks]):
        _put(out, pile if n % 2 else flip(pile), x + dx, y + dy)
    if flames:
        _put(out, _cut(CAVES, FLAMES[flames]), x, y - 2)
    return out


def _fire(room: Spot, middle: Spot, reach: Spot, count: int, sticks: int, flames: str, state: str) -> Image.Image:
    wood = _wood(room, (middle[0], middle[1] + 3), sticks, None if state in ("laid", "ring") else flames)
    if state == "flames":
        return kit.up(wood)
    back, front = _ring(room, middle, reach, count)
    out = Image.new("RGBA", room)
    _shade(out, (middle[0] - reach[0], middle[1] - reach[1], middle[0] + reach[0], middle[1] + reach[1]))
    out.alpha_composite(back)
    if state != "ring":
        out.alpha_composite(wood)
    out.alpha_composite(front)
    return kit.up(out)


def burned_patch() -> Image.Image:
    """A heap of the kindling alight on burned ground, with no stones round it: a step for a recipe, at the packs' 1x."""
    room, burned = (42, 34), Image.new("RGBA", (42, 34))
    _shade(burned, (0, 18, 42, 34))
    _shade(burned, (6, 20, 36, 32))
    burned.alpha_composite(_wood(room, (21, 28), 3, "big"))
    return burned


def camp_fire(state: str) -> Image.Image:
    return _fire((43, 39), (21, 26), (17, 10), 14, 3, "big", state)


def watch_fire(state: str) -> Image.Image:
    return _fire((30, 28), (15, 19), (11, 6), 11, 1, "small", state)


def noose() -> Image.Image:
    """A bent switch, and the thin loop that hangs from its tip and stands open a hand above the ash."""
    return drawing({"rows": "...bbbb.... ..bw..wb... .bw.....c.. .bw.....c.. .bw....c.c. bw....c...c bw....c...c bw....c...c bw....c...c .......ccc.",
                    "b": "wetwood0", "w": "wetwood2", "c": "cord2"})


def snare() -> Image.Image:
    """The switch, tied to the pack's stake, which is driven in to its last hand's breadth."""
    out = Image.new("RGBA", (13, 12))
    _shade(out, (1, 9, 13, 12))
    out.alpha_composite(noose(), (2, 1))
    out.alpha_composite(size(recolour(_cut(FARM, STAKE).crop((0, 0, 4, 12)), "wetwood"), 3, 6), (0, 5))
    return out


def snares(count: int) -> Image.Image:
    """The first `count` of three, each set its own way round."""
    out, one = Image.new("RGBA", (23, 35)), snare()
    for n, at in enumerate(((0, 0), (10, 11), (1, 23))[:count]):
        out.alpha_composite(flip(one) if n == 1 else one, at)
    return kit.up(out)


def _leaned(out: Image.Image, stick: Image.Image, count: int, left: int, foot: int) -> None:
    """Sticks stood against the pole, of several lengths, some one way and some the other."""
    rng = random.Random(5)
    for n in range(count):
        tall = size(stick, stick.width, rng.randrange(13, 18))
        shade = rng.uniform(0.6, 0.85)
        _put(out, mul(flip(tall) if n % 2 else tall, shade, shade * 1.02, shade * 1.1), left + 2 + n * 4, foot - rng.randrange(2))


def rail(state: str, wide: int) -> Image.Image:
    """One pole across two pairs of legs, knee-high, with the wet sticks leaned along it while they dry."""
    out = Image.new("RGBA", (wide, 21))
    camp = kit.load(OUTSIDE)
    frame = mul(trim(camp.crop((22, 269, 58, 288))), 0.8, 0.8, 0.84)
    pole = mul(size(trim(camp.crop((30, 269, 40, 273))), wide - 10, 3), 0.8, 0.8, 0.84)
    for part, x in ((frame.crop((0, 2, 8, 19)), 0), (frame.crop((28, 2, 36, 19)), wide - 8)):
        out.alpha_composite(part, (x, 4))
    out.alpha_composite(pole, (5, 4))
    if state == "drying":
        _leaned(out, trim(camp.crop(STICK)), (wide - 14) // 4, 7, 21)
    return out


def drying(state: str) -> Image.Image:
    return kit.up(rail(state, 36))


def strips() -> Image.Image:
    """The pack's two smoked strips, off their rod: a step for a recipe, at the packs' 1x."""
    out = Image.new("RGBA", (11, 8))
    for n, x in enumerate((114, 120)):
        strip = kit.load(OUTSIDE).crop((x, 268, x + 5, 280))
        for y in (3, 4):
            strip.putpixel((0, y), (0, 0, 0, 0))
            strip.putpixel((4, y), (0, 0, 0, 0))
        out.alpha_composite(trim(strip).crop((0, 0, 5, 8)), (n * 6, 0))
    return out
