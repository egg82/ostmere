"""What lies on the low ground past the ruin, seen from the camp: the way out through the gap, and the old field over the
crest. The way's shape is a picture made for this game, in the colours of the packs' own path; the field is the packs' soil,
drawn row by row as it lies away from the eye. Both are hazier the farther they lie. Worked at the packs' 1x."""
from __future__ import annotations

import random
from bisect import bisect_left
from collections.abc import Callable

from PIL import Image, ImageChops

from draw import kit, rim, valley
from draw.place import H, W, canvas
from grounds import build, lay
from pieces.ops import halve

CORNER = (140, 52)
"""Where the made way's left top lies, (column, row)."""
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


def _load(img: Image.Image) -> kit.Pixels:
    px = img.load()
    assert px is not None
    return px


def _light(c: tuple[int, int, int, int]) -> int:
    return 299 * c[0] + 587 * c[1] + 114 * c[2]


def _ramp() -> list[tuple[int, int, int, int]]:
    """The colours of the ground `track` as the camp's paths are laid, dark to light, its few darkest and palest left out."""
    flat = Image.new("RGBA", (96, 512))
    lay.put(flat, {"of": "track", "line": [[48, -20], [48, 532]], "wide": 56}, lay.SEED)
    small = halve(flat)
    px = _load(small)
    laid = sorted((c for x in range(small.width) for y in range(small.height) if (c := kit.rgba(px, x, y))[3] == 255), key=_light)
    return laid[len(laid) // 50:-len(laid) // 50]


def track(walls: Image.Image) -> Image.Image:
    """The way going off through the gap to the crest: its shape and shading are the made picture `grounds/camp_way`, its
    colours the ground `track`."""
    way, ramp = kit.made("grounds/camp_way"), _ramp()
    px, lights = _load(way), [_light(c) for c in ramp]
    spots = [(x, y) for y in range(way.height) for x in range(way.width) if kit.rgba(px, x, y)[3]]
    own = [_light(kit.rgba(px, x, y)) for x, y in spots]
    lo, hi = sorted(own)[len(own) // 4], sorted(own)[-len(own) // 6]        # its edge to the ramp's dark end, its worn middle to the light
    out, rng = Image.new("RGBA", (W // 2, H // 2)), random.Random(lay.SEED)
    for (x, y), light in zip(spots, own, strict=True):
        row = CORNER[1] + y
        if row < 74 or rng.random() < (79 - row) / 5:        # its near end goes out into the camp's ground
            aim = lights[0] + (light - lo) / (hi - lo) * (lights[-1] - lights[0])
            out.putpixel((CORNER[0] + x, row), ramp[min(bisect_left(lights, aim), len(ramp) - 1)])
    return _shown(out, _veiled, walls)


def field(walls: Image.Image) -> Image.Image:
    """Ploughed ground on the far slope, its foot behind the crest. One row of the pack's furrows is drawn out to all of them."""
    soil, out = kit.grade(kit.load(FURROWS), **SOIL), Image.new("RGBA", (W // 2, H // 2))
    px = _load(soil)
    for x in FIELD[1]:
        for y in range(FIELD[0] + (x % 23 > 14), int(valley.crest_y(2 * x)) // 2):
            furrow = (x - FAN[0]) / (y - FAN[1]) / APART
            out.putpixel((x, y), kit.rgba(px, int(furrow * 8) % 16 + 2, 16))
    return _shown(out, valley.on_slope, walls)
