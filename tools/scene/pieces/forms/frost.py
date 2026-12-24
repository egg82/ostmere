"""Frost over the whole of the town's open ground. It lies flat, under whatever stands there, and is left out over the stream
and its warm bank and in a ring round what keeps the ground warm."""
from __future__ import annotations

import math
import random
import tomllib
from pathlib import Path

from PIL import Image, ImageDraw

from pieces.ops import CLEAR
from pieces.palette import INKS, RAMPS

SIZE = (480, 224)
"""The town as the stretch with the frost shows it, at 1x."""
STONE, FIRE = (108, 123), (136, 108)
"""The middle of the warm stone and of the clay hearth (`warm_stone`, `clay_hearth` in spots.jsonl), at 1x."""
RING = (46, 33)
"""How far the bare ground goes, across and down: far enough that it shows round what stands on it, and the stone's takes in
the hearth."""
TOWN = Path(__file__).resolve().parents[2] / "grounds/recipes/town.toml"


def _bare() -> tuple[Image.Image, int]:
    """Where the ground is wet, and the row it starts at, from the town's own ground."""
    town = tomllib.loads(TOWN.read_text())["town"]
    mask = Image.new("L", SIZE, 0)
    draw = ImageDraw.Draw(mask)
    for shape in town["shapes"]:
        if shape["of"] not in ("water", "damp"):
            continue
        if "oval" in shape:
            draw.ellipse([n / 2 for n in shape["oval"]], fill=255)
        else:
            wide, line = shape["wide"] // 2, [(x / 2, y / 2) for x, y in shape["line"]]
            draw.line(line, fill=255, width=wide, joint="curve")
    return mask, town["far"] // 2


def film(warm: tuple[int, int]) -> Image.Image:
    """Faint enough that two records may lay the same film. Single pale pixels, thicker in drifts with no edge, and here and there a pale top edge to a lump of ash."""
    rng = random.Random(12)
    mask, far = _bare()
    white = [INKS["frost"], INKS["white"], RAMPS["frost"][2]]
    out = Image.new("RGBA", SIZE, CLEAR)
    for y in range(far, SIZE[1]):
        for x in range(SIZE[0]):
            roll, colour, long = rng.random(), rng.choice(white), rng.randrange(2, 4)
            near = math.hypot((x - warm[0]) / RING[0], (y - warm[1]) / RING[1])
            drift = 0.5 + 0.25 * (math.sin(x / 23 + y / 11) + math.sin(x / 9 - y / 17))
            share = (0.03 + 0.1 * drift) * min((y - far) / 14, 1) * min(max((near - 1) * 4, 0), 1)
            if roll >= share or mask.getpixel((x, y)):
                continue
            edge = roll < share * 0.06 and near > 1.3
            for step in range(long if edge else 1):
                if x + step < SIZE[0] and not mask.getpixel((x + step, y)):
                    out.putpixel((x + step, y), (*colour, 150 if edge else 100))
    return out
