"""The end moment's two lights: thin cracks in the ground round the hearth, faintly lit from below, and a light on the far
ridge that is not the player's fire. Both are screen-blended lights, drawn pre-grade, so they survive the dusk grade's
darkening and still read.

Palette: the cracks are a dull ember red at low strength, a different red from the fire's orange (the fire is the
player's, this is the ground's own); the ridge light is a pale cool yellow-white, apart from the fire, because it is
someone else's.
"""
from __future__ import annotations

import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from draw import kit
from draw.place import RIDGE, H, W

HALF = 2
"""Cracks are drawn at half size and scaled up with NEAREST, so a crack is as coarse as the art's own pixels."""
SQUASH = 0.46
"""The floor seen at a slant: a step's height is this much of its width."""
START_R = 14
"""Half-size x-radius where a crack leaves the ground: just out from under the fire ring's stones."""
CRACKS = 7
"""Main cracks running out from the hearth."""
STEP = (3.0, 6.5)
"""A crack's straight segment length, half-size, so it reads as jagged breaks rather than a drawn curve."""
REACH = (40, 68)
"""How far a main crack runs out, half-size."""
TURN = 0.42
"""The most a crack turns at each break, radians."""


def _crack(d: ImageDraw.ImageDraw, rng: random.Random, start: tuple[float, float], angle: float, reach: float,
           level: int, depth: int) -> None:
    """One crack: straight segments with sharp turns, dimming as it runs out, forking now and then."""
    x, y = start
    run = 0.0
    while run < reach:
        step = rng.uniform(*STEP)
        angle += rng.uniform(-TURN, TURN)
        nx, ny = x + step * math.cos(angle), y + step * SQUASH * math.sin(angle)
        fill = max(40, int(level * (1 - 0.6 * run / reach)))
        d.line(((round(x), round(y)), (round(nx), round(ny))), fill=fill)
        x, y, run = nx, ny, run + step
        if depth < 2 and rng.random() < 0.18:
            _crack(d, rng, (x, y), angle + rng.choice((-1, 1)) * rng.uniform(0.5, 1.0), (reach - run) * 0.6,
                   int(fill * 0.8), depth + 1)


def crack_mask(size: tuple[int, int], centre: tuple[float, float], floor_y: float, seed: int) -> Image.Image:
    """The cracks as an L mask at full size: crisp lines running out from the hearth, nothing above the wall's foot (they
    run under it)."""
    rng = random.Random(seed)
    small = Image.new("L", (size[0] // HALF, size[1] // HALF), 0)
    d = ImageDraw.Draw(small)
    c = (centre[0] / HALF, centre[1] / HALF)
    first = rng.uniform(0, math.tau)
    for k in range(CRACKS):
        a = first + k * math.tau / CRACKS + rng.uniform(-0.3, 0.3)
        start = (c[0] + START_R * math.cos(a), c[1] + START_R * SQUASH * math.sin(a))
        _crack(d, rng, start, a, rng.uniform(*REACH), 255, 0)
    mask = kit.resize(small, size)
    fade = Image.new("L", size, 255)
    fd = ImageDraw.Draw(fade)
    for y in range(int(floor_y) - 14, int(floor_y)):
        fd.line(((0, y), (size[0], y)), fill=int(255 * (y - (floor_y - 14)) / 14))
    fd.rectangle((0, 0, size[0], int(floor_y) - 14), fill=0)
    return ImageChops.multiply(mask, fade)


def crack_glow(size: tuple[int, int], centre: tuple[float, float], floor_y: float, seed: int) -> Image.Image:
    """A light for a screen blend: the crack lines in a dull ember red, with a close faint haze, so the ground reads as
    cracked and lit from below rather than painted."""
    lines = crack_mask(size, centre, floor_y, seed)
    haze = kit.point(lines.filter(ImageFilter.GaussianBlur(2)), lambda v: min(255, v * 2))
    rgba = Image.new("RGBA", size, (0, 0, 0, 0))
    for mask, colour, strength in ((haze, (110, 22, 12), 0.45), (lines, (186, 54, 32), 1.0)):
        layer = Image.new("RGBA", size, (*colour, 255))
        layer.putalpha(kit.point(mask, lambda v, s=strength: int(v * s)))
        rgba.alpha_composite(layer)
    return rgba


def ridge() -> Image.Image:
    """The light on the ridge, where it stands in the scene."""
    return ridge_light((W, H), RIDGE)


def ridge_light(size: tuple[int, int], at: tuple[float, float]) -> Image.Image:
    """A small steady light far off: a pale core with a thin halo, no flicker and no reach (it is a long way off)."""
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    halo = Image.new("L", size, 0)
    ImageDraw.Draw(halo).ellipse((at[0] - 11, at[1] - 11, at[0] + 11, at[1] + 11), fill=150)
    halo = halo.filter(ImageFilter.GaussianBlur(5))
    glow = Image.new("RGBA", size, (206, 200, 150, 255))
    glow.putalpha(halo)
    img.alpha_composite(glow)
    d = ImageDraw.Draw(img)
    x, y = int(at[0]) // 2 * 2, int(at[1]) // 2 * 2
    d.rectangle((x - 2, y - 2, x + 1, y + 1), fill=(244, 238, 196, 255))
    d.rectangle((x - 4, y, x + 3, y + 1), fill=(236, 230, 180, 150))
    return img
