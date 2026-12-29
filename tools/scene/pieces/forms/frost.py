"""Frost over the whole of the town's open ground. It lies flat, under whatever stands there, and is left out over the stream
and its warm bank and in a ring round what keeps the ground warm."""
from __future__ import annotations

import math
import random
import tomllib
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from draw import kit
from draw.hoar import FROST, WASH, broken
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
THIN = 36
"""Over how many rows the film thins out at its foot, where the picture's ground goes on."""
WHOLE = (480, 416)
"""The whole of the town's picture, at 1x."""
TOWN = Path(__file__).resolve().parents[2] / "grounds/recipes/town.toml"


def _bare() -> tuple[Image.Image, int]:
    """Where the ground is wet, and the row it starts at, from the town's own ground."""
    town = tomllib.loads(TOWN.read_text())["town"]
    mask = Image.new("L", SIZE, 0)
    draw = ImageDraw.Draw(mask)
    for shape in town["shapes"]:
        if shape["of"] not in ("brook", "earth"):
            continue
        if "oval" in shape:
            draw.ellipse([n / 2 for n in shape["oval"]], fill=255)
        else:
            wide, line = shape["wide"] // 2, [(x / 2, y / 2) for x, y in shape["line"]]
            draw.line(line, fill=255, width=wide, joint="curve")
    return mask, town["far"] // 2


def film(warm: tuple[int, int]) -> Image.Image:
    """White patches on the open ground as in the frost of the third day: dots thick in a pale wash, bare ground between
    them and round `warm`, and the patches smaller and fewer down to none at the foot of the stretch. Faint enough
    that two records may lay the same film."""
    rng = random.Random(12)
    mask, far = _bare()
    patches = broken(SIZE, (16, 9), rng, 160).tobytes()
    out = Image.new("RGBA", SIZE, CLEAR)
    for y in range(far, SIZE[1]):
        for x in range(SIZE[0]):
            roll = rng.random()
            near = math.hypot((x - warm[0]) / RING[0], (y - warm[1]) / RING[1])
            ends = min((y - far) / 14, (SIZE[1] - y) / THIN, 1)
            held = patches[y * SIZE[0] + x] / 255 * ends * min(max((near - 1) * 4, 0), 1)
            if held <= 0.25 or mask.getpixel((x, y)):
                continue
            out.putpixel((x, y), (*FROST, 105) if roll < held * 0.45 else (*WASH, min(5, int(held * 7)) * 8))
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


def _laid(town: lay.Recipe, *of: str) -> Image.Image:
    """Where the town's ground is one of these, by the outlines it is drawn with."""
    size = (WHOLE[0] * 2, WHOLE[1] * 2)
    out = Image.new("L", size)
    for i, s in enumerate(town["shapes"]):
        if s["of"] in of:
            out = ImageChops.lighter(out, lay.shape(size, s, lay.SEED + i))
    return kit.resize(out, WHOLE)


def over_town() -> Image.Image:
    """The frost of the third night over the whole picture, at the scene's scale: a pale wash in broad drifts right up to the
    stream's banks, and white dots along the stones' feet and in the paths. Bare round the warm stone."""
    rng = random.Random(17)
    town = tomllib.loads(TOWN.read_text())["town"]
    size, far = (WHOLE[0] * 2, WHOLE[1] * 2), town["far"] // 2
    solid, wet = kit.resize(lay.stones(size, town), WHOLE), _laid(town, "earth", "brook").tobytes()
    feet = solid.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(4))
    lies = ImageChops.lighter(feet, _laid(town, "path"))
    held = ImageChops.multiply(lies, broken(WHOLE, (7, 5), rng, 80)).tobytes()
    drifts = broken(WHOLE, (22, 12), rng, 70).tobytes()
    stone = solid.tobytes()
    out = Image.new("RGBA", WHOLE, CLEAR)
    for y in range(far, WHOLE[1]):
        for x in range(WHOLE[0]):
            at = y * WHOLE[0] + x
            roll = rng.random()
            near = math.hypot((x - STONE[0]) / RING[0], (y - STONE[1]) / RING[1])
            cover = min(max(near - 1, 0), 1) * min((y - far) / 14, 1) * (0.35 + 0.65 * drifts[at] / 255)
            if cover <= 0.05 or wet[at] or stone[at]:
                continue
            if roll < cover * held[at] / 255 * 0.45:
                out.putpixel((x, y), (*FROST, 105))
            else:
                out.putpixel((x, y), (*WASH, min(5, int(cover * 7)) * 8))
    return kit.up(out)
