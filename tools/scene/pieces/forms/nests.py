"""Paper nests: hanging drops of scalloped layers."""
from __future__ import annotations

import math
import random
from collections.abc import Sequence

from PIL import Image

from pieces.ops import CLEAR, Px, remap
from pieces.recipe import States

LAYERS: tuple[Px, ...] = ((226, 222, 208, 255), (204, 200, 188, 255), (204, 200, 188, 255), (172, 168, 158, 255),
                          (140, 136, 130, 255), (104, 100, 98, 255))
"""A layer's six rows, its lit top to the dark under its lip."""
EDGE, MARK, HOLE = (44, 42, 48, 255), (70, 62, 66, 255), (36, 30, 36, 255)


def nest(w: int, h: int) -> Image.Image:
    """A fat drop, widest below its middle, with a round hole three quarters of the way down."""
    img, rng = Image.new("RGBA", (w, h)), random.Random(4)
    for y in range(h):
        t = y / (h - 1)
        half = w / 2 * math.sin(math.pi * t ** 0.8) ** 0.6 if 0 < t < 1 else 1.5
        for x in range(w):
            off = abs(x - (w - 1) / 2)
            if off > half:
                continue
            row = (y + round(2.4 * abs(math.sin((x + 5 * (y // 6 % 2)) * math.pi / 10)))) % 6
            ink = EDGE if off > half - 1.3 or y in (0, h - 1) else LAYERS[row]
            if row == 2 and ink != EDGE and rng.random() < 0.3:
                ink = MARK
            hole = math.hypot(x - w * 0.56, y - h * 0.75) / (h * 0.1)
            img.putpixel((x, y), HOLE if hole < 1 else EDGE if hole < 1.35 else ink)
    return img


def burnt(img: Image.Image) -> Image.Image:
    """Black in ragged bites from the outside in, brown behind them."""
    rng, w, h = random.Random(7), img.width, img.height
    ragged = [rng.uniform(-0.12, 0.12) for _ in range(w + h)]

    def bite(x: int, y: int, p: Px) -> Px:
        far = math.hypot((x - w / 2) / (w / 2), (y - h * 0.55) / (h * 0.55)) + ragged[x + y]
        return CLEAR if far > 1 else (31, 29, 31, 255) if far > 0.8 else (96, 66, 44, 255) if far > 0.66 else p
    return remap(img, bite)


def paper_nests(_: Sequence[Image.Image]) -> States:
    return {"cart_size": nest(58, 48), "_small": nest(26, 24), "burnt": burnt(nest(26, 24))}
