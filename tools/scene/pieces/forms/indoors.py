"""Pieces for indoors whose best drawings are on other sheets of the packs than their rows name."""
from __future__ import annotations

from collections.abc import Sequence

from PIL import Image

from draw import kit
from grounds import lay
from pieces.ops import halve
from pieces.recipe import States

FORT, HOME = "tf_farmandfort/ff_master_tile_sheet.png", "hometown_TFcolor_update_8.24/_tfrecolor_8.24/1X/tilesets/tileB_inside.png"
TRESTLE = (514, 276, 44, 20)
"""A rough table on FORT: its top is the first 13 rows, its edge and legs the rest."""
STRING = (84, 81, 7, 15)
"""What hangs drying from a peg, on HOME."""
SEAM = 2
"""How wide the torn edge of the packs' small map is."""


def _cut(sheet: str, box: tuple[int, int, int, int]) -> Image.Image:
    x, y, w, h = box
    return kit.load(sheet).crop((x, y, x + w, y + h))


def _long(table: Image.Image, width: int) -> Image.Image:
    """The table with its middle repeated until it is this wide."""
    end, mid = 14, table.crop((14, 0, table.width - 14, table.height))
    out = Image.new("RGBA", (width, table.height))
    for x in range(end, width - end, mid.width):
        out.paste(mid, (x, 0))
    out.paste(table.crop((0, 0, end, table.height)), (0, 0))
    out.paste(table.crop((table.width - end, 0, table.width, table.height)), (width - end, 0))
    return out


def _low(table: Image.Image) -> Image.Image:
    """A bench of it: the same edge and legs under a top four rows deep."""
    out = Image.new("RGBA", (table.width, table.height - 9))
    out.paste(table.crop((0, 0, table.width, 4)), (0, 0))
    out.paste(table.crop((0, 13, table.width, table.height)), (0, 4))
    return out


def hall_inside(_: Sequence[Image.Image]) -> States:
    """The long table and a bench, and the floor and wall that the ground `hall` is laid with."""
    trestle = _cut(FORT, TRESTLE)
    return {"_long": _long(trestle, 96), "_low": _low(_long(trestle, 50)),
            "_floor": halve(lay.fill((320, 192), "planks", lay.SEED)), "_wall": halve(lay.fill((320, 52), "plank_wall", lay.SEED))}


def cellar_stores(_: Sequence[Image.Image]) -> States:
    return {"_string": _cut(HOME, STRING), "_board": _low(_long(_cut(FORT, TRESTLE), 62)).crop((0, 0, 62, 6))}


def _sheet(small: Image.Image, width: int, height: int) -> Image.Image:
    """The packs' small map with its torn edge laid round a bigger sheet, and nothing drawn on it."""
    paper = small.crop(small.getchannel("A").getbbox())
    w, h, s, px = paper.width, paper.height, SEAM, paper.load()
    assert px is not None
    out = Image.new("RGBA", (width, height), kit.rgba(px, s, h - s - 2))
    for x in range(s, width - s):
        at = s + (x - s) % (w - 2 * s)
        out.paste(paper.crop((at, 0, at + 1, s)), (x, 0))
        out.paste(paper.crop((at, h - s, at + 1, h)), (x, height - s))
    for y in range(s, height - s):
        at = s + (y - s) % (h - 2 * s)
        out.paste(paper.crop((0, at, s, at + 1)), (0, y))
        out.paste(paper.crop((w - s, at, w, at + 1)), (width - s, y))
    for left, x in ((0, 0), (w - s, width - s)):
        for top, y in ((0, 0), (h - s, height - s)):
            out.paste(paper.crop((left, top, left + s, top + s)), (x, y))
    return out


def maps(parts: Sequence[Image.Image]) -> States:
    return {f"_{w}x{h}": _sheet(parts[0], w, h) for w, h in ((28, 24), (52, 40), (52, 44), (40, 18), (40, 30))}
