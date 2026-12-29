"""Lengths of cut road, laid as the grounds lay their own path (grounds/lay.py, `track`): the packs' edge and worn middle."""
from __future__ import annotations

import random

from PIL import Image

from day_one.dayone_world import behind
from day_sixteen.daysixteen_made import LINE, STRETCHES
from draw.place import canvas
from draw.valley import on_slope
from grounds import lay

NEAR, FAR = 16.0, 9.0
"""Its half width at its foot and where it leaves the picture's top, in the scene's pixels."""
FOOT = LINE[0][1]
OPEN = 4
"""The last rows over which its foot goes out into the path or the ground that it leaves from."""


def _middle(top: int) -> list[tuple[float, int]]:
    """The road's middle in every other row, from under its foot up to row `top`."""
    return [(LINE[0][0] - 14, FOOT + 20)] + [(x0 + (x1 - x0) * (y0 - y) / (y0 - y1), y) for (x0, y0), (x1, y1) in zip(LINE, LINE[1:], strict=False)
                                             for y in range(y0, max(y1, top), -2)]


def _outline(top: int) -> list[tuple[int, int]]:
    """Up its left side and down its right, narrower as it goes away, with a round end short of the picture's top."""
    left: list[tuple[int, int]] = []
    right: list[tuple[int, int]] = []
    for x, y in _middle(top):
        half = FAR + (NEAR - FAR) * y / FOOT
        if top and y - top < half:
            half *= (1 - (1 - (y - top) / half) ** 2) ** 0.5
        left.append((round(x - half), y))
        right.append((round(x + half), y))
    return left + right[::-1]


def road(state: str) -> Image.Image:
    """The road as far as `state` (a key of `STRETCHES`) reaches."""
    rng, out = random.Random(lay.SEED), canvas()
    lay.put(out, {"of": "track", "area": _outline(STRETCHES[state])}, lay.SEED)
    out.paste((0, 0, 0, 0), (0, FOOT, out.width, out.height))
    for y in range(FOOT - OPEN, FOOT, 2):
        for x in range(0, out.width, 2):
            if rng.random() < (y + 2 - FOOT + OPEN) / (OPEN + 2):
                out.paste((0, 0, 0, 0), (x, y, x + 2, y + 2))
    return out


def far_road(state: str, walls: Image.Image) -> Image.Image:
    """The same road on the far slope, seen from the camp over the ruin's wall."""
    return behind(on_slope(road(state)), walls)
