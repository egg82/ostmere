"""Shapes of land the packs have no drawing of."""
from __future__ import annotations

import math
from collections.abc import Sequence

from PIL import Image

from draw import kit
from pieces.ops import halve, mul
from pieces.recipe import States

HILL, CREST = (134, 142, 150, 255), (152, 159, 166, 255)
"""Paler than the ridge in front of it, as far hills are through ash, and paler still along its top."""


def second_ridge(_: Sequence[Image.Image]) -> States:
    """One long uneven hill, its foot flat where the nearer ridge hides it."""
    img = Image.new("RGBA", (240, 34))
    for x in range(img.width):
        rise = 11 * math.sin(x / 38 - 0.6) + 5 * math.sin(x / 13 + 1) + 2 * math.sin(x / 5)
        top = round(max(0, min(33, 17 - rise * math.sin(math.pi * x / 239) + 15 * abs(x / 119.5 - 1) ** 2)))
        for y in range(top, img.height):
            img.putpixel((x, y), CREST if y < top + 2 else HILL)
    return {"ridge": img}


def short_drying_wall(_: Sequence[Image.Image]) -> States:
    """The drying wall's own rail and wood (draw/parts.py's `rack` and `wood_drying`), three quarters as long. The wood
    stands behind the rail, as it does there, darker, so that its cut ends don't pass for flames."""
    fort = kit.load(kit.FORT)
    img = Image.new("RGBA", (72, 56))
    for c, r, x, y in ((10, 1, 6, 12), (10, 2, 30, 14)):
        img.alpha_composite(mul(kit.tile(fort, c, r), 0.72, 0.74, 0.8), (x, y))
    img.alpha_composite(kit.tile(fort, 0, 10, 1, 1), (0, 20))
    img.alpha_composite(kit.tile(fort, 1.69, 10, 1.06, 1), (32, 20))
    return {"short": halve(img)}
