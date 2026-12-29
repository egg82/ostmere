"""What lies on the low ground past the ruin, seen from the camp: the way out through the gap, and the old field over the
crest. Both are the packs' own ground, laid flat and then drawn row by row as it lies away from the eye: the farther a
row, the narrower and the hazier. Worked at the packs' 1x."""
from __future__ import annotations

import random
from collections.abc import Callable
from itertools import pairwise

from PIL import Image, ImageChops

from draw import kit, rim, valley
from draw.place import H, W, canvas
from grounds import build, lay
from pieces.ops import halve

WAY = ((78, 151), (74, 149), (70, 149), (66, 150), (62, 149), (58, 146), (55, 145), (53, 145))
"""The way's middle, (row, column), from inside the gap up to the crest."""
EYE = 44
"""The row it would shrink to nothing at."""
BROAD = 0.52
"""How many columns it is wide for each row it lies under EYE."""
FLAT = 28
"""How wide the way is laid before it is drawn off into the distance."""
CLEARER = 0.55
"""How much of the low ground's haze the way takes: with all of it, it is lost at the crest."""
FURROWS = "curated/terrain/terrain_summer_ff_field_plot_b.png"
FIELD = (44, range(112, 176))
"""The field's first row and its columns: the walls hide its sides, and the crest its foot."""
FAN = (146, 30)
"""Where its furrows would meet, (column, row)."""
APART = 0.21
"""How far apart they are for each row below that."""
SOIL = kit.Grade(sat=0.0, mul=(0.95, 0.98, 1.08), bright=0.7, contrast=0.85)


def _between(points: tuple[tuple[int, int], ...], row: int) -> float:
    for (y0, x0), (y1, x1) in pairwise(points):
        if y1 <= row <= y0:
            return x0 + (x1 - x0) * (y0 - row) / (y0 - y1)
    raise ValueError(f"row {row} is off the way")


def _in_front(walls: Image.Image) -> Image.Image:
    """The ruin, the stones along the rim and the trees out there: all that stands before the ground."""
    rng = random.Random(lay.SEED)
    valley.lowland(rng, rim.edge(canvas()))
    stones = lay.stones(build.sizes()["town"], build.recipes()["town"]).crop((0, 0, W, H))
    trees = kit.point(valley.trees(rng).getchannel("A"), lambda v: 255 if v else 0)
    return ImageChops.lighter(ImageChops.lighter(stones, trees), walls)


def _shown(small: Image.Image, hazy: Callable[[Image.Image], Image.Image], walls: Image.Image) -> Image.Image:
    out = hazy(kit.up(small))
    out.putalpha(ImageChops.subtract(out.getchannel("A"), _in_front(walls)))
    return out


def _veiled(img: Image.Image) -> Image.Image:
    """Each row hazier the farther it lies, as the low ground is."""
    out = Image.new("RGBA", img.size)
    for y in range(0, img.height, 2):
        strip = img.crop((0, y, img.width, y + 2))
        fog = Image.new("RGBA", strip.size, (*valley.HAZE, 255))
        veil = Image.blend(strip, fog, valley.veil_at(y) * CLEARER)
        veil.putalpha(strip.getchannel("A"))
        out.paste(veil, (0, y))
    return out


def track(walls: Image.Image) -> Image.Image:
    """The way of the ground `road`, going off through the gap to the crest."""
    flat = Image.new("RGBA", (96, 512))
    lay.put(flat, {"of": "track", "line": [[48, -20], [48, 532]], "wide": 2 * FLAT}, lay.SEED)
    way, out, rng = halve(flat), Image.new("RGBA", (W // 2, H // 2)), random.Random(lay.SEED)
    for y in range(WAY[-1][0], WAY[0][0] + 1):
        wide, mid = BROAD * (y - EYE), _between(WAY, y)
        along = round(2400 / (y - EYE)) % way.height
        for x in range(round(mid - wide / 2), round(mid + wide / 2)):
            at = way.width / 2 + (x + 0.5 - mid) / wide * (FLAT - 7)
            if y < 74 or rng.random() < (79 - y) / 5:
                out.putpixel((x, y), kit.rgba(_load(way), min(max(int(at), 0), way.width - 1), along))
    return _shown(out, _veiled, walls)


def _load(img: Image.Image) -> kit.Pixels:
    px = img.load()
    assert px is not None
    return px


def field(walls: Image.Image) -> Image.Image:
    """Ploughed ground on the far slope, its foot behind the crest. One row of the pack's furrows is drawn out to all of them."""
    soil, out = kit.grade(kit.load(FURROWS), **SOIL), Image.new("RGBA", (W // 2, H // 2))
    px = _load(soil)
    for x in FIELD[1]:
        for y in range(FIELD[0] + (x % 23 > 14), int(valley.crest_y(2 * x)) // 2):
            furrow = (x - FAN[0]) / (y - FAN[1]) / APART
            out.putpixel((x, y), kit.rgba(px, int(furrow * 8) % 16 + 2, 16))
    return _shown(out, valley.on_slope, walls)
