"""The hoar of a frost night: its two colours, and the noise that breaks it into patches."""
from __future__ import annotations

import random

from PIL import Image

from draw import kit

FROST, WASH = (226, 232, 240), (176, 190, 208)
"""A white dot, and the pale wash it lies in."""


def broken(size: tuple[int, int], cell: tuple[int, int], rng: random.Random, above: int) -> Image.Image:
    """Patches about `cell` across with soft edges, and nothing between them: noise brighter than `above`."""
    grain = (size[0] // cell[0] + 1, size[1] // cell[1] + 1)
    noise = Image.frombytes("L", grain, bytes(rng.randrange(256) for _ in range(grain[0] * grain[1])))
    return kit.point(kit.resize(noise, size, Image.Resampling.BICUBIC), lambda v: max(0, min(255, (v - above) * 3)))
