"""Stones laid by hand into round things: cairns, a drum of wall, a hill and what stands under it."""
from __future__ import annotations

import math
import random
from collections.abc import Sequence

from PIL import Image, ImageDraw

from pieces.ops import Px, light, recolour, remap, shade_of, sub
from pieces.palette import INKS, RAMPS
from pieces.recipe import States

DARK: Px = (*INKS["ink"], 255)
SMALL, LARGE = ((23, 8, 7, 6), (4, 5, 10, 7)), ((4, 5, 10, 7), (50, 3, 13, 9), (66, 2, 13, 11))
"""Boxes of single stones and of pairs in the row of loose ones both cairns and hill are given."""



def cairn(loose: Image.Image, w: int, h: int, gap: bool) -> Image.Image:
    """Courses laid from the top down, each lower one over the foot of the one above; `gap` leaves it open in front."""
    img, rng = Image.new("RGBA", (w, h)), random.Random(6)
    stones = [recolour(sub(loose, *b), "stone") for b in (*SMALL, *LARGE)]
    tops = list(range(0, h - 9, 5)) + [h - 9]
    for n, y in enumerate(tops):
        half = (w / 2) * (0.3 + 0.7 * (n / (len(tops) - 1)) ** 0.75)
        ImageDraw.Draw(img).rectangle((round(w / 2 - half) + 2, y + 3, round(w / 2 + half) - 3, y + 6), fill=(*RAMPS["stone"][0], 255))
        x = w / 2 - half
        while x < w / 2 + half - 4:
            s = rng.choice(stones[1:4] if n else stones[:2])
            img.alpha_composite(s, (round(min(x, w / 2 + half - s.width)), min(y + rng.randrange(2), h - s.height)))
            x += s.width - 1
    if gap:
        mid, top = w // 2, h - 27
        draw = ImageDraw.Draw(img)
        draw.ellipse((mid - 9, top, mid + 8, top + 17), fill=DARK)
        draw.rectangle((mid - 9, top + 9, mid + 8, h - 2), fill=DARK)
        for y in range(top + 9, h - 5, 5):
            for x in (mid - 14, mid + 7):
                img.alpha_composite(stones[0], (x, y))
        for x, y in ((mid - 14, top + 2), (mid + 4, top + 2), (mid - 5, top - 5)):
            img.alpha_composite(stones[1], (x, y))
    return img


def drum(bay: Image.Image, w: int, wall: int, deep: int) -> Image.Image:
    """The bay run round a circle seen a little from above: the near wall, darker as it turns away, and the far one's
    inside over it."""
    img, r = Image.new("RGBA", (w, wall + deep)), w / 2
    for x in range(w):
        across = (x + 0.5 - r) / r
        turn = math.sqrt(1 - across ** 2)
        u = int(math.asin(across) * r + bay.width / 2) % bay.width
        far, near = round(deep / 2 * (1 - turn)), round(deep / 2 * (1 + turn))
        for y in range(far, near + wall):
            inside = y < near
            p = bay.getpixel((u if not inside else -u % bay.width, (y - (far if inside else near)) % bay.height))
            assert isinstance(p, tuple)
            k = (0.42 if inside else 0.45 + 0.55 * turn) * (1.18 if near <= y < near + 2 or y < far + 2 else 1)
            img.putpixel((x, y), (min(int(p[0] * k), 255), min(int(p[1] * k), 255), min(int(p[2] * k), 255), 255))
    return img


def line_of(loose: Image.Image, n: int) -> Image.Image:
    """n cairns going away up to the right, each smaller and paler than the one before it."""
    img, x = Image.new("RGBA", (300, 64)), 300
    for i in reversed(range(n)):
        k = 1 - 0.055 * i
        pale = 0.6 * i / n
        one = remap(cairn(loose, round(38 * k), round(42 * k), False), lambda _x, _y, p, a=pale: (
            int(p[0] + (178 - p[0]) * a), int(p[1] + (182 - p[1]) * a), int(p[2] + (188 - p[2]) * a), p[3]))
        x = round(262 * i / (n - 1) * (1 - 0.018 * i) * 1.22)
        img.alpha_composite(one, (min(x, 300 - one.width), 63 - round(3.4 * i * (1 - 0.035 * i)) - one.height))
    return img


def cairns(cuts: Sequence[Image.Image]) -> States:
    bay = recolour(sub(cuts[2], 0, 2, 24, 20), "stone")
    ring = drum(bay, 128, 38, 20)
    draw = ImageDraw.Draw(ring)
    draw.ellipse((53, 28, 74, 49), fill=DARK)
    draw.rectangle((53, 39, 74, 57), fill=DARK)
    whole = cairn(cuts[0], 38, 42, False)
    return {"whole": whole, "open": cairn(cuts[0], 38, 42, True), "round_wall": ring,
            "twelve": line_of(cuts[0], 12)}


def round_hearth(cuts: Sequence[Image.Image]) -> States:
    bay = recolour(sub(cuts[0], 4, 13, 24, 10), "stone")
    return {f"_ring_{n}": drum(bay, 64, high, 22) for n, high in enumerate((5, 13, 22, 32, 42), 1)}


def rise(x: int, w: int, h: int) -> float:
    """How high a hill w wide and h high stands at x."""
    return h * max(0.0, 1 - abs((x + 0.5) / (w / 2) - 1) ** 2.4) ** 0.62


def hill(ash: Image.Image, w: int, h: int, low: float = 0) -> Image.Image:
    """Ash heaped in a dome, light from the upper left; `low` sinks its middle by that share."""
    img = Image.new("RGBA", (w, h))
    for x in range(w):
        side = (x + 0.5) / (w / 2) - 1
        top = h - rise(x, w, h) * (1 - low * max(0.0, 1 - side ** 2)) + 0.6 * math.sin(x / 3.1) * (1 - side ** 2)
        for y in range(max(0, round(top)), h):
            p = ash.getpixel((x % ash.width, y % ash.height))
            assert isinstance(p, tuple)
            down = (y - top) / h
            k = 0.95 - 0.35 * side - 0.55 * down + (light((p[0], p[1], p[2], 255)) - 0.4) * 1.1
            img.putpixel((x, y), (*shade_of(RAMPS["ash"], k * 0.8), 255))
    return img


def broken_shell(cuts: Sequence[Image.Image]) -> States:
    w, h, rng = 150, 78, random.Random(11)
    bay, wall = recolour(sub(cuts[1], 0, 2, 24, 20), "stone"), Image.new("RGBA", (w, h))
    bite = 0
    for x in range(w):
        if x % 5 == 0:
            bite = rng.randrange(0, 13)
        turn = math.sqrt(1 - ((x + 0.5) / (w / 2) - 1) ** 2)
        u = int(math.asin((x + 0.5) / (w / 2) - 1) * w / 2 + bay.width / 2) % bay.width
        top = round(h - rise(x, w, h) + bite)
        for y in range(top, h):
            p = bay.getpixel((u, y % bay.height))
            assert isinstance(p, tuple)
            k = (0.5 + 0.5 * turn) * (1.25 if y < top + 2 else 1)
            wall.putpixel((x, y), (min(int(p[0] * k), 255), min(int(p[1] * k), 255), min(int(p[2] * k), 255), 255))
    return {"ash_hill": hill(cuts[0], w, h), "_wall": wall, "_bank": hill(cuts[0], w, 50, 0.72)}
