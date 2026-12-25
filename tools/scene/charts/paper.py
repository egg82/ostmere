"""The old paper that the city is drawn on: folded and carried about for years, and never nailed to anything."""
from __future__ import annotations

import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

from charts.hand import OVER, Drift, Spot
from charts.hide import Skin, cloud
from draw import kit

OLD = Skin((176, 158, 122), (208, 193, 160), (224, 212, 183))
BROWNED = (122, 92, 56)
FOLDS = ((.335, .668), (.497,))
"""Where it was folded, across and down, in shares of the sheet."""


def edge(rng: random.Random, size: tuple[int, int]) -> list[Spot]:
    """Cut straight once. The corners have worn round, and here and there it has torn a little."""
    w, h = size
    corners = [(8.0, 8.0), (w - 8.0, 8.0), (w - 8.0, h - 8.0), (8.0, h - 8.0)]
    out: list[Spot] = []
    for (ax, ay), (bx, by) in zip(corners, [*corners[1:], corners[0]], strict=True):
        long = math.hypot(bx - ax, by - ay)
        along, inward = ((bx - ax) / long, (by - ay) / long), (-(by - ay) / long, (bx - ax) / long)
        sway, fray, worn = Drift(rng, 260), Drift(rng, 17), rng.uniform(7, 15)
        tears = [(rng.uniform(.12, .88) * long, rng.uniform(4, 8), rng.uniform(5, 11)) for _ in range(rng.choice((0, 1, 1)))]
        for at in range(0, round(long), 2):
            off = 1.6 * sway(at) + .7 * fray(at)
            off += sum(worn * math.exp(-end / worn * 1.6) for end in (at, long - at))
            off += sum(deep * math.exp(-((at - where) / wide) ** 2) for where, deep, wide in tears)
            out.append((ax + along[0] * at + inward[0] * off, ay + along[1] * at + inward[1] * off))
    return out


def paper(size: tuple[int, int], seed: str) -> Image.Image:
    rng = random.Random(f"{seed}/paper")
    fibre = Image.frombytes("L", size, rng.randbytes(size[0] * size[1])).filter(ImageFilter.GaussianBlur(.9))
    sheet = Image.blend(Image.blend(cloud(rng, size, 190), cloud(rng, size, 41), .3), ImageOps.autocontrast(fibre), .16)
    img = ImageOps.colorize(_folded(rng, sheet), OLD.dark, OLD.light, OLD.middle)
    img.paste(BROWNED, mask=_spotted(rng, size))
    big = Image.new("L", (size[0] * OVER, size[1] * OVER), 0)
    ImageDraw.Draw(big).polygon([(x * OVER, y * OVER) for x, y in edge(rng, size)], fill=255)
    shape = kit.resize(big, size, Image.Resampling.BOX)
    for soft, most in ((30, 74), (3, 70)):   # browner toward the edge, where the air got at it
        near = kit.point(ImageOps.invert(shape.filter(ImageFilter.GaussianBlur(soft))), lambda v, m=most: min(m, v * 8 // 10))
        img.paste(BROWNED, mask=ImageChops.multiply(near, kit.point(cloud(rng, size, 60), lambda v: 120 + v * 135 // 255)))
    out = img.convert("RGBA")
    out.putalpha(shape)
    return out


def _folded(rng: random.Random, sheet: Image.Image) -> Image.Image:
    """Each fold is a dark line with a light one beside it, and the panel past it lies at another slant to the light."""
    w, h = sheet.size
    slant, lines = Image.new("L", sheet.size, 128), Image.new("L", sheet.size, 128)
    shade, pen = ImageDraw.Draw(slant), ImageDraw.Draw(lines)
    downs, acrosses = [0, *(round(w * f) for f in FOLDS[0]), w], [0, *(round(h * f) for f in FOLDS[1]), h]
    for n, (left, right) in enumerate(zip(downs, downs[1:], strict=False)):
        for m, (top, foot) in enumerate(zip(acrosses, acrosses[1:], strict=False)):
            shade.rectangle((left, top, right, foot), fill=128 + (13 if (n + m) % 2 else -13))
    for x in downs[1:-1]:
        _crease(rng, pen, [(x, y) for y in range(0, h, 4)], (1, 0))
    for y in acrosses[1:-1]:
        _crease(rng, pen, [(x, y) for x in range(0, w, 4)], (0, 1))
    pressed = Image.blend(sheet, slant.filter(ImageFilter.GaussianBlur(7)), .4)
    return Image.blend(pressed, lines.filter(ImageFilter.GaussianBlur(.8)), .34)


def _crease(rng: random.Random, pen: ImageDraw.ImageDraw, path: list[Spot], side: tuple[int, int]) -> None:
    sway = Drift(rng, 120)
    for (tone, off) in ((40, 0.0), (226, 2.4)):
        pen.line([(x + side[0] * (off + sway(x + y)), y + side[1] * (off + sway(x + y))) for x, y in path], fill=tone, width=2)


def _spotted(rng: random.Random, size: tuple[int, int]) -> Image.Image:
    """The brown spots that come in old paper."""
    spots = Image.new("L", size, 0)
    pen = ImageDraw.Draw(spots)
    for _ in range(size[0] * size[1] // 9000):
        x, y, r = rng.uniform(0, size[0]), rng.uniform(0, size[1]), rng.choice((1.2, 1.6, 2.2, 3.4))
        pen.ellipse((x - r, y - r, x + r, y + r), fill=rng.randint(30, 80))
    return spots.filter(ImageFilter.GaussianBlur(1.1))
