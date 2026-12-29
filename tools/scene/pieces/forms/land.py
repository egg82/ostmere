"""Shapes of land the packs have no drawing of."""
from __future__ import annotations

import math
import random
from collections.abc import Sequence

from PIL import Image, ImageChops

from draw import kit, rim, valley
from draw.place import LIP, canvas
from grounds import build, lay
from pieces.ops import halve, mul
from pieces.recipe import States

RIDGE = 22
"""How many rows of the scene the second line of hills has above the near one's haze, at most."""
SLOPE = 80
"""The far slope's pixels are darker than this in blue, and all the land before it is paler."""


def second_ridge(_: Sequence[Image.Image]) -> States:
    """A line of hills behind the far slope of the ground `road`: that slope's own pixels, hazier, wherever nothing stands before them."""
    size, recipe = build.sizes()["road"], build.recipes()["road"]
    land, above = valley.lowland(random.Random(lay.SEED), rim.edge(canvas())), int(LIP) - recipe["far"]
    bare = halve(land.crop((0, above, size[0], above + RIDGE)))
    seen = halve(lay.lay(size, recipe)).crop((0, 0, *bare.size))
    apart = ImageChops.difference(bare.convert("RGB"), seen.convert("RGB")).convert("L")
    img, px = bare.copy(), bare.load()
    assert px is not None
    for x in range(img.width):
        top = round(4 + 2.2 * math.sin(x / 23 + 0.4) + 1.3 * math.sin(x / 9))
        for y in range(img.height):
            red, green, blue, _alpha = kit.rgba(px, x, y)
            if y < top or blue > SLOPE or apart.getpixel((x, y)):
                img.putpixel((x, y), (0, 0, 0, 0))
            else:
                k = 0.7 if y == top else 0.45
                img.putpixel((x, y), (*(round(c + (h - c) * k) for c, h in zip((red, green, blue), valley.HAZE, strict=True)), 255))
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
