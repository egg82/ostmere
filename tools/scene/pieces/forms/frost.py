"""Frost over the whole of the town's open ground. It lies flat, under whatever stands there, and is left out over the stream
and its warm bank and in a ring round what keeps the ground warm."""
from __future__ import annotations

import math
import random
import tomllib
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from draw import kit
from grounds import lay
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


def rime(warm: tuple[int, int]) -> Image.Image:
    """White on the town's stones, in patches: a bright top edge, flecks on their faces and along their feet, and nothing
    in the ring round `warm`."""
    rng = random.Random(13)
    water, _ = _bare()
    town = tomllib.loads(TOWN.read_text())["town"]
    size = (SIZE[0] * 2, SIZE[1] * 2)
    solid = kit.resize(lay.stones(size, town), SIZE)
    top = ImageChops.subtract(solid, ImageChops.offset(solid, 0, 1))
    foot = ImageChops.subtract(solid.filter(ImageFilter.MaxFilter(7)), solid)
    grain = (SIZE[0] // 6 + 1, SIZE[1] // 4 + 1)
    noise = Image.frombytes("L", grain, bytes(rng.randrange(256) for _ in range(grain[0] * grain[1])))
    patches = kit.resize(noise, SIZE, Image.Resampling.BICUBIC).tobytes()
    masks = [(top.tobytes(), 0.9, 225, 80), (solid.tobytes(), 0.45, 170, 130), (foot.tobytes(), 0.4, 135, 125)]
    white = [INKS["frost"], INKS["white"], RAMPS["frost"][2]]
    out = Image.new("RGBA", SIZE, CLEAR)
    for y in range(SIZE[1]):
        for x in range(SIZE[0]):
            roll, colour = rng.random(), rng.choice(white)
            at = y * SIZE[0] + x
            found = next(((share, alpha, over) for mask, share, alpha, over in masks if mask[at]), None)
            if found is None or water.getpixel((x, y)) or math.hypot((x - warm[0]) / RING[0], (y - warm[1]) / RING[1]) < 1:
                continue
            share, alpha, over = found
            if patches[at] > over and roll < share:
                out.putpixel((x, y), (*colour, alpha))
    return out
