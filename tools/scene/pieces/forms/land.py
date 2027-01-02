"""Shapes of land the packs have no drawing of."""
from __future__ import annotations

import math
import random
from collections.abc import Sequence

from PIL import Image, ImageChops

from draw import kit, rim, valley
from draw.place import LIP, canvas
from grounds import build, lay
from pieces.forms import camp
from pieces.forms.drawn import painted
from pieces.ops import halve
from pieces.palette import RAMPS, Rgb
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
    """The drying rail (forms/camp.py) with its wood, three quarters as long."""
    return {"short": camp.rail("drying", 27)}


def stumps(_: Sequence[Image.Image]) -> States:
    """The stump that the grounds stand along their roads."""
    return {"_grey": halve(lay.thing("stump"))}


NORTH_ROAD = ((0, 74, 11), (22, 70, 11), (52, 64, 10), (76, 54, 9), (87, 43, 7), (98, 34, 4), (112, 20, 2), (122, 6, 2))
"""The middle of the `lamp_road` picture's road from its fifth cairn on, and how far it goes to each side, in the picture's halves."""


def road_crust(top: str) -> Image.Image:
    """Plates of crust along the road, closer together the further off, with the road seen between them."""
    rng = random.Random(41)
    w, h = NORTH_ROAD[-1][0] + 1, 88
    seeds = [(rng.randrange(w), rng.randrange(h)) for _ in range(420)]

    def dot(x: int, y: int) -> tuple[Rgb, int] | None:
        (x0, y0, r0), (x1, y1, r1) = next((a, b) for a, b in zip(NORTH_ROAD, NORTH_ROAD[1:]) if x <= b[0])
        k = (x - x0) / (x1 - x0)
        if abs(y - y0 - k * (y1 - y0)) > r0 + k * (r1 - r0) - rng.random() * 2 or rng.random() * 12 > x + 2:
            return None
        far = sorted(math.hypot(x - a, 1.8 * (y - b)) for a, b in seeds)
        gap = far[1] - far[0]
        return None if gap < 0.9 else (RAMPS[top][3], 120) if gap < 1.7 else (RAMPS["ash"][2], 100)
    return painted(w, h, dot)
