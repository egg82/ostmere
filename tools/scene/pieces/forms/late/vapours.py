"""The packs' round puffs, thinned, going up and fading out; and the fog that lies at knee height."""
from __future__ import annotations

import math
import random
import tomllib
from collections.abc import Callable, Sequence
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from draw import kit, smoke
from pieces.forms.drawn import loop, painted
from pieces.figures import sitting
from pieces.ops import CLEAR, mul, remap
from pieces.people.body import FEET, Figure
from pieces.palette import RAMPS, Rgb
from pieces.recipe import States

Frame = Callable[[float], Image.Image]
PALE = (0.92, 0.9, 0.9)
"""Steam: the pack's blue-white brought down to the grey of what stands round it."""
GREY = (0.62, 0.62, 0.66)
"""Smoke."""


def rising(size: tuple[int, int], feet: Sequence[tuple[int, int]], tall: int, sizes: tuple[int, int], alpha: float,
           tint: tuple[float, float, float], count: int = 8) -> Frame:
    """Puffs from each of `feet`, `tall` pixels up, growing and fading. A loop lifts each by four places and every fourth
    is alike, so the last frame runs into the first."""
    own = [mul(p, *tint) for p in smoke.puffs()]

    def frame(t: float) -> Image.Image:
        whole = Image.new("RGBA", size, CLEAR)
        for n, (x, foot) in enumerate(feet):
            for i in reversed(range(-4, count)):
                up = (i + 4 * t) / count
                if not 0 <= up < 1:
                    continue
                wide = round(sizes[0] + (sizes[1] - sizes[0]) * up)
                puff = kit.resize(own[min(int(up * 3), 2)], (wide, max(round(wide * 0.7), 2)))
                fade = alpha * min(1.0, 0.4 + up * 4) * (1 - up) ** 0.8
                puff = remap(puff, lambda _x, _y, p, f=fade: (p[0], p[1], p[2], round(p[3] * f)))
                side = (-1, 1, 0, 2)[(i + n) % 4] * (0.5 + up)
                whole.alpha_composite(puff, (max(round(x + side - wide / 2), 0), max(round(foot - up * tall - puff.height), 0)))
        return whole
    return frame


def knee_fog(thick: int, sun: bool) -> Image.Image:
    """One bank as deep as a child is tall, soft at both ends, its top frayed; `sun` is the pale patch over it."""
    rng, (w, h) = random.Random(24), (300, 30)
    fray = [rng.randrange(3) for _ in range(w)]
    grey = RAMPS["ash"]

    def dot(x: int, y: int) -> tuple[Rgb, int] | None:
        far = math.hypot((x - 210) / 7, (y - 5) / 5)
        if sun and far < 1:
            return grey[3], 190 if far < 0.65 else 110
        top = 12 + round(2 * math.sin(x / 17) + math.sin(x / 7)) + fray[x] // 2
        level = min(1.0, x / 40, (w - 1 - x) / 40, (y - top + 1) / 5, (h - y) / 4)
        return None if level <= 0 else (grey[2 if y < top + 4 else 1], round(thick * level / 16) * 16)
    return painted(w, h, dot)


SPRING = (103, 98)
"""Where the top left of the hot pool's canvas is in the spring's picture: its foot is the bottom of its spot's box."""


def _canvas(x: int, y: int) -> tuple[int, int]:
    return (x - SPRING[0]) // 2, (y - SPRING[1]) // 2


def _water(size: tuple[int, int]) -> Image.Image:
    """The spring's water as its ground recipe has it, in from the edge by more than the edge is ragged."""
    ground = tomllib.loads((Path(__file__).parents[3] / "grounds/recipes/galleries.toml").read_text())["spring"]
    area = next(s["area"] for s in ground["shapes"] if s["of"] == "warm_water")
    out = Image.new("L", size)
    ImageDraw.Draw(out).polygon([_canvas(x, y) for x, y in area], fill=255)
    return out.filter(ImageFilter.MinFilter(5))


def _sitter(sheet: str, n: int) -> Image.Image:
    """One of the packs' people sat down facing left, thin in colour and with bare feet."""
    img = kit.load(f"timefantasy_characters/timefantasy_characters/sheets/{sheet}.png")
    w, h = img.width // 4, img.height // 2
    who = sitting(Figure(img.crop((n % 4 * w, n // 4 * h, n % 4 * w + w, n // 4 * h + h))), "left")
    for x in range(FEET[0] - 10, FEET[0] - 4):
        for y in range(FEET[1] - 4, FEET[1] - 1):
            p = who.getpixel((x, y))
            assert isinstance(p, tuple)
            if p[3] == 255 and max(p[:3]) > 70:
                who.putpixel((x, y), (*RAMPS["tan"][3], 255))
    return mul(who, 0.78, 0.74, 0.72)


def hot_pool() -> States:
    """The ground has the pool and the crack: low steam on the water, and two people sat by the crack."""
    size = (162, 56)
    steaming = rising(size, [_canvas(x, y) for x, y in ((232, 172), (250, 158), (262, 184), (280, 164), (296, 180), (316, 170), (346, 196), (392, 212))], 10, (7, 15), 0.26, GREY, 12)
    water, people = _water(size), Image.new("RGBA", size, CLEAR)
    for sheet, n, x, y in (("npc1", 0, 122, 134), ("npc2", 2, 140, 160)):
        at, layer = _canvas(x, y), Image.new("RGBA", size, CLEAR)
        layer.paste(_sitter(sheet, n), (at[0] - FEET[0], at[1] - FEET[1]))
        people.alpha_composite(layer)

    def frame(t: float) -> Image.Image:
        steam_up = steaming(t)
        steam_up.putalpha(ImageChops.multiply(steam_up.getchannel("A"), water))
        return Image.alpha_composite(people, steam_up)
    return loop("pool", frame)


def flat_layer(t: float) -> Image.Image:
    """One even, thin layer, its edges frayed and its ends thinned out. The fray creeps along it."""
    rng = random.Random(6)
    top, foot = [rng.choice((2, 3, 3, 4)) for _ in range(96)], [rng.choice((6, 7, 7, 8)) for _ in range(96)]

    def dot(x: int, y: int) -> tuple[Rgb, int] | None:
        at = (x - round(t * 8)) % 96 if (x // 3) % 2 else x
        if not top[at] <= y <= foot[at] or min(x, 95 - x) < (y * 5 + at) % 7:
            return None
        return RAMPS["ash"][2], 150
    return painted(96, 10, dot)


def steam() -> States:
    return (loop("flat", flat_layer) | loop("logs", rising((48, 22), ((9, 22), (24, 20), (38, 22)), 18, (4, 9), 0.6, PALE))
            | {"_wisps": rising((58, 56), ((10, 55), (30, 52), (47, 55)), 50, (5, 12), 0.55, PALE)(0.25)})


def thin_smoke() -> States:
    return loop("thin", rising((12, 52), ((5, 51),), 47, (4, 9), 0.75, GREY, 12))
