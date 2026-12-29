"""The edge of a path, a bank or a pool, laid from the edge that a pack drew for the same two grounds, round any outline.

A pack draws one ground lying in another as a square block. Each row of pixels in from an outline takes the same row in from
that side of the block, so a bend has the pack's own edge and nothing is bent or blurred. All of it is at the packs' 1x."""
from __future__ import annotations

import random
from typing import Any

from PIL import Image, ImageChops, ImageFilter

from draw import kit

Rim = dict[str, Any]
SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))
"""Which way is in from the left, right, top and bottom; a later one is laid over an earlier."""
RUN = 16
"""The middle of a block's side, which a pack draws to repeat, is this many pixels."""


def _in(mask: Image.Image, dx: int, dy: int) -> Image.Image:
    """The mask moved in from one side. What it leaves at the picture's border stays, so a path runs out of the picture
    with no edge across it."""
    out = mask.copy()
    out.paste(mask, (dx, dy))
    return out


def _row(block: Image.Image, dx: int, dy: int, n: int, size: tuple[int, int]) -> Image.Image:
    """Row `n` in from one side of the block, repeated along that side over the whole picture."""
    long, far = (block.height, block.width - 1) if dx else (block.width, block.height - 1)
    at, start = n if dx + dy > 0 else far - n, (long - RUN) // 2
    line = block.crop((at, start, at + 1, start + RUN) if dx else (start, at, start + RUN, at + 1))
    wide = kit.resize(line, (size[0], RUN) if dx else (RUN, size[1]))
    out = Image.new("RGBA", size)
    for y in range(0, size[1], wide.height):
        for x in range(0, size[0], wide.width):
            out.paste(wide, (x, y))
    return out


def _over(row: Image.Image) -> Image.Image:
    """Where a row of the block is still the ash that hangs over the edge: paler than the shadow and greyer than earth."""
    r, _, b = row.convert("RGB").split()
    grey = kit.point(ImageChops.subtract(r, b), lambda v: 255 if v < 27 else 0)
    pale = kit.point(row.convert("L"), lambda v: 255 if v > 70 else 0)
    return ImageChops.darker(grey, pale)


def edge(mask: Image.Image, rim: Rim) -> tuple[Image.Image, Image.Image]:
    """The edge inside an outline, and the mask less what the ground around hangs over it. With `hung`, the block is the
    ground around instead, and is read from its own inside out. `from` and `deep`, the row to start at and how many, are for the
    top and bottom and then for the sides."""
    x, y, w, h = rim["box"]
    block = kit.load(rim["sheet"]).crop((x, y, x + w, y + h))
    g = rim["grade"]
    shown = kit.grade(block, g["sat"], tuple(g["mul"]), g["bright"], g["contrast"])
    out, left = Image.new("RGBA", mask.size), mask.copy()
    for dx, dy in SIDES:
        first, deep = rim["from"][bool(dx)], rim["deep"][bool(dx)]
        for k in range(deep):
            here = ImageChops.subtract(ImageChops.darker(mask, _in(mask, dx * k, dy * k)), _in(mask, dx * (k + 1), dy * (k + 1)))
            if not here.getbbox():
                continue
            side = (-dx, -dy, first - k) if rim.get("hung") else (dx, dy, first + k)
            out.paste(_row(shown, *side, mask.size), (0, 0), here)
            if rim.get("hung"):
                left.paste(255, (0, 0), here)
                left.paste(0, (0, 0), ImageChops.darker(here, _over(_row(block, *side, mask.size))))
    return out, left


def to_border(mask: Image.Image, by: int) -> Image.Image:
    """The mask with its outer `by` rows and columns the same as the next ones in: a ragged outline has slid off them."""
    out, (w, h) = mask.copy(), mask.size
    for x in range(by):
        out.paste(out.crop((by, 0, by + 1, h)), (x, 0))
        out.paste(out.crop((w - by - 1, 0, w - by, h)), (w - 1 - x, 0))
    for y in range(by):
        out.paste(out.crop((0, by, w, by + 1)), (0, y))
        out.paste(out.crop((0, h - by - 1, w, h - by)), (0, h - 1 - y))
    return out


def within(mask: Image.Image, by: int) -> Image.Image:
    """The mask drawn in by so many pixels on every side but the picture's border."""
    return mask.filter(ImageFilter.MinFilter(2 * by + 1))


def ruts(size: tuple[int, int], line: list[tuple[int, int]], apart: int, seed: int) -> Image.Image:
    """Two wheel ruts along a line, `apart` from each other, each wandering by a pixel and broken where it has filled in."""
    out = Image.new("L", size)
    for side in (-1, 1):
        rng = random.Random(seed + side)
        off, run, there = 0, 0, True
        for (x0, y0), (x1, y1) in zip(line, line[1:], strict=False):
            for x in range(x0, x1):
                if run == 0:
                    there = not there
                    run = rng.randint(14, 44) if there else rng.randint(4, 16)
                    off = max(-1, min(1, off + rng.choice((-1, 0, 1))))
                run -= 1
                y = round(y0 + (y1 - y0) * (x - x0) / (x1 - x0)) + side * apart // 2 + off
                if there and 0 <= x < size[0]:
                    out.paste(255, (x, y, x + 1, y + 2))
    return out
