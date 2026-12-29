"""What lies over a whole picture, drawn at the picture's own size (its `cover` rows in scenes.jsonl), and one small fire's
own round of fog. All at 1x, so half the picture's pixels."""
from __future__ import annotations

import math
import random
from collections.abc import Callable

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat

from draw import kit
from grounds import build, lay
from pieces.forms.drawn import loop, over, painted, silhouettes, wave
from pieces.ops import CLEAR, halve
from pieces.palette import RAMPS
from pieces.recipe import States

TOWN, PLACE = (480, 416), (240, 144)
GAP, FIRE = (130, 86), (136, 111)
"""Today's GAP and FIRE (tools/scene/draw/place.py)."""
PALE = (176, 184, 194)
"""Today's fog (tools/scene/day_one/dayone_world.py)."""
SKY = 46
"""How many rows of the town are sky, down to the hills."""
THICK, THIN = (22, 34, 46, 58, 70, 84), (12, 20, 28, 36)
Weight = Callable[[int, int], float]


def _field(size: tuple[int, int], weight: Weight) -> Image.Image:
    """Worked every fourth pixel, which is far finer than it changes."""
    w, h = size[0] // 4, size[1] // 4
    at = bytes(round(255 * weight(x * 4 + 2, y * 4 + 2)) for y in range(h) for x in range(w))
    return kit.resize(Image.frombytes("L", (w, h), at), size, Image.Resampling.BILINEAR)


def bank(size: tuple[int, int], levels: tuple[int, ...], seed: int, weight: Weight) -> Image.Image:
    """Today's soft drifts over a haze, as much of it at each point as `weight` says, snapped to a few strengths."""
    rng, (w, h) = random.Random(seed), size
    mask = Image.new("L", size, 120)
    draw = ImageDraw.Draw(mask)
    for _ in range(w * h // 3200):
        cx, cy, rx, ry = rng.randrange(-20, w + 20), rng.randrange(h), rng.randrange(40, 110), rng.randrange(8, 22)
        draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
    alpha = ImageChops.multiply(mask.filter(ImageFilter.GaussianBlur(5)), _field(size, weight))
    out = Image.new("RGBA", size, (*PALE, 255))
    out.putalpha(Image.eval(alpha, lambda v: max((lv for lv in levels if v >= lv * 2), default=0)))
    return out


def towards(at: tuple[int, int], least: float, reach: float) -> Weight:
    """All of it at `at`, falling to `least` at `reach` and beyond."""
    return lambda x, y: 1 - (1 - least) * min(math.hypot(x - at[0], y - at[1]) / reach, 1)


def lit(weight: Weight) -> Weight:
    """As `weight`, but clear round the fire and full again a few steps out."""
    return lambda x, y: weight(x, y) * min(max((math.hypot(x - FIRE[0], (y - FIRE[1]) * 1.4) - 34) / 44, 0), 1)


def fog_covers() -> States:
    gap = towards(GAP, 0.45, 360)
    flats, trunks = towards((239, 40), 0.3, 220), towards((120, 0), 0.6, 160)
    town = {f"camp_{name}": bank(TOWN, levels, seed, gap) for name, levels, seed in (("thick", THICK, 23), ("thin", THIN, 24))}
    dark = {f"camp_{name}_night": bank(TOWN, levels, seed, lit(gap)) for name, levels, seed in (("thick", THICK, 23), ("thin", THIN, 24))}
    boar = over((silhouettes(), 72, 16), (bank(PLACE, THICK, 25, trunks), 0, 0), size=PLACE)
    return town | dark | {"flats": bank(PLACE, THICK, 26, flats), "trunks_shapes": boar, "round_thin": round_fog()}


def round_fog() -> Image.Image:
    """Fog round a small fire: no edge to it, and thinnest over the fire."""
    def weight(x: int, y: int) -> float:
        d = math.hypot((x - 47.5) / 48, (y - 19.5) / 20)
        return min(max((1 - d) * 2, 0), 1) * min(0.35 + d * 2, 1)
    return bank((96, 40), THICK, 27, weight)


def blown_cover() -> States:
    """Flecks going level over the whole town. Half repeat every 96 across and half every 160, so together they repeat no
    sooner than the picture is wide, and each goes its own repeat in a loop, so the loop meets itself."""
    rng, (w, h) = random.Random(27), TOWN
    flecks = [(period, rng.randrange(period), rng.randrange(h), rng.randrange(2, 4))
              for period, n in ((96, 100), (160, 170)) for _ in range(n)]

    def frame(t: float) -> Image.Image:
        img = Image.new("RGBA", TOWN, CLEAR)
        for period, x, y, long in flecks:
            for at in range(int((x + t * period) % period), w, period):
                for i in range(long):
                    img.putpixel(((at + i) % w, y), (*RAMPS["ash"][1 if i else 0], 230))
        return img
    return loop("camp_blown", frame)


def _open_sky() -> Callable[[int, int], bool]:
    """Where the ground `town` shows bare sky: down to SKY, a pixel that is no other colour than most of its row."""
    band = halve(lay.lay(build.sizes()["town"], build.recipes()["town"])).convert("RGBA").crop((0, 0, TOWN[0], SKY))
    px = band.load()
    assert px is not None
    rows = [ImageStat.Stat(band.crop((0, y, band.width, y + 1))).median for y in range(SKY)]
    return lambda x, y: y < SKY and sum(abs(a - b) for a, b in zip(kit.rgba(px, x, y), rows[y], strict=True)) < 14


def star_cover() -> States:
    """The stars alone, in the sky of the town, fewer the lower they are."""
    rng, (w, h), bare = random.Random(5), TOWN, _open_sky()
    spots = [(rng.randrange(w), int(SKY * rng.random() ** 1.4)) for _ in range(110)]
    stars = {at: (rng.random(), i) for i, at in enumerate(spots) if bare(*at)}

    def frame(t: float) -> Image.Image:
        def dot(x: int, y: int) -> tuple[tuple[int, int, int], int] | None:
            if (x, y) not in stars:
                return None
            turn, i = stars[x, y]
            k = 0.85 + 0.15 * wave(t + turn) if i % 5 == 0 else 0.9 if i % 3 == 0 else 0.6
            return (225, 230, 240), round(255 * k)
        return painted(w, h, dot)
    return loop("camp_stars", frame)
