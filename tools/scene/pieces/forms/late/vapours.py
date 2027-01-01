"""The packs' round puffs, thinned, going up and fading out; and the fog that lies at knee height."""
from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence

from PIL import Image

from draw import kit, smoke
from pieces.forms.drawn import loop, painted
from pieces.ops import CLEAR, mul, remap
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
        far = math.hypot((x - 66) / 7, (y - 5) / 5)
        if sun and far < 1:
            return grey[3], 190 if far < 0.65 else 110
        top = 12 + round(2 * math.sin(x / 17) + math.sin(x / 7)) + fray[x] // 2
        level = min(1.0, x / 40, (w - 1 - x) / 40, (y - top + 1) / 5, (h - y) / 4)
        return None if level <= 0 else (grey[2 if y < top + 4 else 1], round(thick * level / 16) * 16)
    return painted(w, h, dot)


def hot_pool() -> States:
    """The ground has the pool: only what goes up off it."""
    return loop("pool", rising((48, 50), ((16, 46), (32, 43)), 30, (10, 22), 0.5, PALE, 12))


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
