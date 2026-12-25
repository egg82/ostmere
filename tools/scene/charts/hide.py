"""The bare hides the maps are drawn on."""
from __future__ import annotations

import math
import random
from collections.abc import Callable
from typing import NamedTuple

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

from charts.hand import OVER, Drift
from draw import kit

type Colour = tuple[int, int, int]
type Outline = Callable[[random.Random, tuple[int, int]], list[tuple[float, float]]]


class Skin(NamedTuple):
    dark: Colour
    middle: Colour
    light: Colour


BROWN = Skin((128, 108, 80), (181, 163, 130), (206, 191, 160))
PALE = Skin((150, 134, 107), (196, 181, 151), (217, 204, 177))
SCORCHED = (70, 52, 36)
IRON = (52, 50, 52)


def cloud(rng: random.Random, size: tuple[int, int], grain: int) -> Image.Image:
    """Soft patches about `grain` pixels across."""
    w, h = size[0] // grain + 3, size[1] // grain + 3
    small = Image.frombytes("L", (w, h), rng.randbytes(w * h))
    return ImageOps.autocontrast(kit.resize(small, (w * grain, h * grain), Image.Resampling.BICUBIC).crop((0, 0, *size)))


def outline(rng: random.Random, size: tuple[int, int]) -> list[tuple[float, float]]:
    """A scraped hide pulled out by its corners: the sides are drawn in between them and none is straight."""
    w, h = size
    sway = [Drift(rng, wave) for wave in (170, 190, 150, 210)]
    fray = Drift(rng, 23)

    def inset(side: int, along: float, long: float, sag: float) -> float:
        return 7 + sag * math.sin(math.pi * along / long) ** .7 + 4 * sway[side](along) + .7 * fray(along + 400 * side)
    top = [(x, inset(0, x, w, 13)) for x in range(8, w - 8, 3)]
    right = [(w - inset(1, y, h, 24), y) for y in range(10, h - 10, 3)]
    foot = [(x, h - inset(2, x, w, 12)) for x in range(w - 8, 8, -3)]
    left = [(inset(3, y, h, 26), y) for y in range(h - 10, 10, -3)]
    return [*top, *right, *foot, *left]


def narrow(rng: random.Random, size: tuple[int, int]) -> list[tuple[float, float]]:
    """A strip cut to fit beside another: its sides wander a little and hardly sag."""
    w, h = size
    sway = [Drift(rng, wave) for wave in (130, 170, 110, 190)]
    top = [(x, 5 + 2.4 * sway[0](x)) for x in range(5, w - 5, 3)]
    right = [(w - 5 - 2.4 * sway[1](y), y) for y in range(7, h - 7, 3)]
    foot = [(x, h - 5 - 2.4 * sway[2](x)) for x in range(w - 5, 5, -3)]
    left = [(5 + 2.4 * sway[3](y), y) for y in range(h - 7, 7, -3)]
    return [*top, *right, *foot, *left]


def pale(size: tuple[int, int], seed: str) -> Image.Image:
    return hide(size, seed, PALE)


def hide(size: tuple[int, int], seed: str, skin_of: Skin = BROWN, cut: Outline = outline) -> Image.Image:
    rng = random.Random(f"{seed}/hide")
    skin = Image.blend(Image.blend(cloud(rng, size, 210), cloud(rng, size, 64), .38), cloud(rng, size, 9), .13)
    pores = Image.frombytes("L", size, rng.randbytes(size[0] * size[1])).filter(ImageFilter.GaussianBlur(.8))
    skin = Image.blend(skin, ImageOps.autocontrast(pores), .13)
    skin = _scraped(rng, skin)
    img = ImageOps.colorize(skin, skin_of.dark, skin_of.light, skin_of.middle)
    big = Image.new("L", (size[0] * OVER, size[1] * OVER), 0)
    ImageDraw.Draw(big).polygon([(x * OVER, y * OVER) for x, y in cut(rng, size)], fill=255)
    shape = kit.resize(big, size, Image.Resampling.BOX)
    for soft, most in ((22, 120), (5, 130)):   # browner toward the edge, and dark along it where it curled
        near = kit.point(ImageOps.invert(shape.filter(ImageFilter.GaussianBlur(soft))), lambda v, m=most: min(m, v * 11 // 10))
        img.paste(SCORCHED, mask=ImageChops.multiply(near, kit.point(cloud(rng, size, 48), lambda v: 150 + v * 105 // 255)))
    out = img.convert("RGBA")
    out.putalpha(shape)
    _nailed(rng, out)
    return out


def _scraped(rng: random.Random, skin: Image.Image) -> Image.Image:
    """The long marks of the scraper, all pulled about the same way."""
    marks = Image.new("L", skin.size, 128)
    pen = ImageDraw.Draw(marks)
    for _ in range(260):
        x, y, long = rng.uniform(0, skin.width), rng.uniform(0, skin.height), rng.uniform(40, 190)
        lean = (x / skin.width - .5) * .5 + rng.uniform(-.08, .08)
        pen.line((x, y, x + math.sin(lean) * long, y + math.cos(lean) * long), fill=rng.choice((96, 108, 150, 168)), width=rng.choice((1, 1, 2, 3)))
    return Image.blend(skin, marks.filter(ImageFilter.GaussianBlur(.8)), .34)


def _nailed(rng: random.Random, out: Image.Image) -> None:
    """A nail through each corner."""
    pen = ImageDraw.Draw(out)
    for x, y in ((26, 25), (out.width - 26, 26), (27, out.height - 26), (out.width - 27, out.height - 25)):
        x, y = x + rng.randint(-3, 3), y + rng.randint(-3, 3)
        pen.ellipse((x - 5, y - 3, x + 6, y + 8), fill=(*SCORCHED, 255))
        pen.ellipse((x - 5, y - 5, x + 4, y + 4), fill=(*IRON, 255))
        pen.ellipse((x - 3, y - 4, x, y - 1), fill=(112, 108, 106, 255))
