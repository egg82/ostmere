"""Day thirty-eight's made things, warm because the camp made them: the pipe's trench, dug across the yard from under the
palisade (the far hill's side) to where the forge will stand, with its spoil and the stones turned up digging it heaped
along it, and the glass pipe laid in it a stretch each stage. The trench's earth is the Farm and Fort sheet's tilled soil
and its stones the Ashlands' loose rocks; the pipe is drawn in the caves sheet's glass colours, since the kit has no pipe.

Story spoilers (content/team/week-six/week-six.md, "The pipe (P7)"): never shown to the owner."""
from __future__ import annotations

import math
import random

from PIL import Image, ImageDraw

from day_four.dayfour_made import FARM
from draw import kit
from draw.kit import ASH_B
from draw.place import H, W, put

ROUTE = ((482, 150), (488, 175), (500, 205), (506, 245), (503, 290), (500, 336))
"""The trench's line, from the palisade's foot beside `n6`'s posts (where the pipe comes in from the far hill) down the
open yard between the watch ring and the snares to its end."""
PIPE_END = ROUTE[-1]
"""Where the pipe comes up: the forge (B29) stands here."""
STAGES = 10
"""`forge_pipe`'s stages (day_thirty_eight.toml `cap`): each lays a tenth of the route."""
SOIL = (32, 96, 128, 192)
"""The tilled soil's box on the Farm and Fort sheet: the trench's earth."""
SOIL_GROUND = (137, 80, 63)
"""Its darker furrow brown, under the gaps between the furrows."""
GLASS_RIM, GLASS, GLASS_SHINE = (53, 80, 103), (73, 144, 163), (103, 206, 217)
"""The caves sheet's glass blocks' edge, body and highlight."""
ROCKS = ((0, 2), (1, 2), (3, 2))
"""Loose rocks on the Ashlands sheet (tile column, row)."""
HEAPED = ((0.18, -1), (0.47, 1), (0.78, -1))
"""Where along the route (a fraction of its length) stones lie heaped, and on which side (-1 left, 1 right)."""


def _length() -> float:
    return sum(math.dist(a, b) for a, b in zip(ROUTE, ROUTE[1:]))


def _along(f: float) -> list[tuple[float, float]]:
    """The route from its start to fraction `f` of its length."""
    left = f * _length()
    out: list[tuple[float, float]] = [ROUTE[0]]
    for a, b in zip(ROUTE, ROUTE[1:]):
        step = math.dist(a, b)
        if left <= step:
            t = left / step
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
            return out
        out.append(b)
        left -= step
    return out


def _band(points: list[tuple[float, float]], width: int) -> Image.Image:
    """A mask at the art's half grain of the line through `points` (scene pixels), `width` half-grain pixels wide."""
    half = [(x / 2, y / 2) for x, y in points]
    mask = Image.new("L", (W // 2, H // 2), 0)
    d = ImageDraw.Draw(mask)
    d.line(half, fill=255, width=width, joint="curve")
    for x, y in (half[0], half[-1]):
        d.ellipse((x - width / 2, y - width / 2, x + width / 2, y + width / 2), fill=255)
    return mask


def _soil(dark: float) -> Image.Image:
    """The tilled soil at half grain over a solid ground of its own middle brown, darkened by `dark` (1 keeps it)."""
    tile = kit.load(FARM).crop(SOIL)
    tile = kit.resize(tile, (tile.width // 2, tile.height // 2))
    out = Image.new("RGBA", (W // 2, H // 2), (*SOIL_GROUND, 255))
    for y in range(0, out.height, tile.height):
        for x in range(0, out.width, tile.width):
            out.alpha_composite(tile, (x, y))
    return kit.grade(out, sat=0.7, mul=(1.0, 1.0, 1.0), bright=dark, contrast=1.0)


def trench() -> Image.Image:
    """The whole trench dug: a lip of thrown earth either side, the cut dark inside it, stones heaped by it."""
    route = _along(1.0)
    half = Image.new("RGBA", (W // 2, H // 2))
    half.paste(_soil(1.3), (0, 0), _band(route, 8))
    half.paste(_soil(0.4), (0, 0), _band(route, 4))
    out = kit.up(half)
    rocks = [kit.tile(kit.load(ASH_B), c, r) for c, r in ROCKS]
    rng = random.Random(38)
    for f, side in HEAPED:
        x, y = _along(f)[-1]
        for k in range(2):
            rock = rocks[rng.randrange(len(rocks))]
            box = rock.getchannel("A").getbbox()
            assert box is not None
            put(out, rock.crop(box), x + side * (10 + 8 * k) - (box[2] - box[0]) / 2, y - (box[3] - box[1]) + 4 * k)
    return out


def pipe(stage: int) -> Image.Image:
    """The glass laid in the trench as far as `stage` of `STAGES` reaches, at half grain: a dark rim round the glass, and
    a glint every few pixels along it."""
    route = [(x / 2, y / 2) for x, y in _along(stage / STAGES)]
    half = Image.new("RGBA", (W // 2, H // 2))
    d = ImageDraw.Draw(half)
    d.line(route, fill=(*GLASS_RIM, 255), width=3, joint="curve")
    d.line(route, fill=(*GLASS, 255), width=1)
    body = [(x, y) for y in range(half.height) for x in range(half.width) if half.getpixel((x, y)) == (*GLASS, 255)]
    for x, y in body[::4]:
        half.putpixel((x, y), (*GLASS_SHINE, 255))
    return kit.up(half)
