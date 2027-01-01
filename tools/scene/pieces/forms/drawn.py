"""How the drawn effects are drawn (effects.py): puffs, glows, fog, patches and cracks, and the loop they move in."""
from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence

from PIL import Image, ImageDraw

from pieces.ops import CLEAR, remap, swap, trim
from pieces.palette import INKS, RAMPS, Rgb
from pieces.recipe import States

FRAMES, MS = 8, 160
"""Frames in a loop, and how long each is shown: a loop is 1.28 seconds."""
STILL = 2
"""The frame of a loop that stands for it when nothing may move."""
Dot = Callable[[int, int], tuple[Rgb, int] | None]


def painted(w: int, h: int, dot: Dot) -> Image.Image:
    img = Image.new("RGBA", (w, h), CLEAR)
    for y in range(h):
        for x in range(w):
            if (p := dot(x, y)) is not None and p[1] > 0:
                img.putpixel((x, y), (*p[0], min(p[1], 255)))
    return img


def loop(name: str, frame: Callable[[float], Image.Image]) -> States:
    made = [frame(i / FRAMES) for i in range(FRAMES)]
    return {f"{name}_{i + 1}": img for i, img in enumerate(made)} | {f"{name}_still": made[STILL]}


def wave(t: float) -> float:
    return math.sin(2 * math.pi * t)


def plume(w: int, h: int, ramp: str, wide: tuple[float, float], puffs: int, strong: int, sway: float = 1.0,
          drift: float = 0.0, seed: int = 1) -> Callable[[float], Image.Image]:
    """Puffs going up and growing from the first width to the second, lit on top and grey below so they show on any ground."""
    rng = random.Random(seed)
    own = [(rng.random(), rng.uniform(-1, 1)) for _ in range(puffs)]
    lit, mid, low = RAMPS[ramp][3], RAMPS[ramp][2], RAMPS[ramp][1]

    def frame(t: float) -> Image.Image:
        found: dict[tuple[int, int], tuple[Rgb, int]] = {}
        for i, (turn, side) in enumerate(own):
            up = ((i + turn * 0.6) / puffs + t) % 1
            r = wide[0] + (wide[1] - wide[0]) * up
            cx, cy = w / 2 + side * r * 0.5 + sway * wave(up + turn) + drift * up, h - 1 - up * (h - r)
            a = round(strong * min(up * 6, 1) * (1 - up) ** 0.7)
            for y in range(int(cy - r), int(cy + r) + 1):
                for x in range(int(cx - r), int(cx + r) + 1):
                    if 0 <= x < w and 0 <= y < h and (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                        shade = lit if y < cy - r * 0.2 else mid if y < cy + r * 0.45 else low
                        if a > found.get((x, y), (lit, 0))[1]:
                            found[x, y] = (shade, a)
        return painted(w, h, lambda x, y: found.get((x, y)))
    return frame


PUFF = (48, 32)
"""A cell of the packs' smoke: thick, breaking up and nearly gone across, then the thin wisp, four frames down each."""


def pack_smoke(sheet: Image.Image, ramp: str, w: int, h: int, column: Sequence[tuple[int, int, int, int]]) -> Callable[[float], Image.Image]:
    """The packs' own smoke set one over another: (across, 0 for thick or 4 for thin, the middle, the foot) each, the first
    lowest, and each a frame on from the one under it. It thins out towards the top."""
    grey = swap(sheet, "any", ramp)

    def frame(t: float) -> Image.Image:
        whole = Image.new("RGBA", (w, h), CLEAR)
        for i, (col, row, x, foot) in reversed(list(enumerate(column))):
            at = (col * PUFF[0], (row + (int(t * 4) + i) % 4) * PUFF[1])
            cell = trim(grey.crop((*at, at[0] + PUFF[0], at[1] + PUFF[1])))
            layer = Image.new("RGBA", whole.size, CLEAR)
            layer.paste(cell, (x - cell.width // 2, foot - cell.height))
            whole.alpha_composite(layer)
        return remap(whole, lambda x, y, p: (p[0], p[1], p[2], round(p[3] * min(0.9, 0.12 + 1.5 * y / h))))
    return frame


def patch(w: int, h: int, colours: Sequence[Rgb], strong: int, seed: int, hole: float = 0.0) -> Image.Image:
    """An oval on the ground, its edge broken into single pixels; `hole` is how much of its middle is left out."""
    rng = random.Random(seed)

    def dot(x: int, y: int) -> tuple[Rgb, int] | None:
        d = math.hypot((x - w / 2 + 0.5) / (w / 2), (y - h / 2 + 0.5) / (h / 2))
        edge = min((1 - d) * 5, (d - hole) * 5 if hole else 9)
        return (rng.choice(colours), strong) if rng.random() < edge else None
    return painted(w, h, dot)


def flame(w: int, h: int, seed: int = 3) -> Callable[[float], Image.Image]:
    """One small flame: a tongue that leans and stretches, red at its edge and pale at its heart."""
    hot = RAMPS["ember"]

    def frame(t: float) -> Image.Image:
        tall = h * (0.84 + 0.12 * wave(t + seed / 7))

        def dot(x: int, y: int) -> tuple[Rgb, int] | None:
            up = (h - 1 - y) / tall
            if up > 1:
                return None
            half = w / 2 * (1 - up) ** 0.7 * (0.75 + 0.5 * min(up * 4, 1) * (1 - up))
            off = abs(x - (w - 1) / 2 - 1.4 * up * wave(t + up)) / max(half, 0.3)
            return None if off > 1 else (hot[1 if off > 0.75 or up > 0.85 else 2 if off > 0.4 or up > 0.55 else 3], 255)
        return painted(w, h, dot)
    return frame


def glow(w: int, h: int, colours: tuple[Rgb, Rgb], strong: int, swell: float = 0.12) -> Callable[[float], Image.Image]:
    """Light with no edge, in four steps, breathing once a loop."""
    def frame(t: float) -> Image.Image:
        k = 1 - swell + swell * wave(t)

        def dot(x: int, y: int) -> tuple[Rgb, int] | None:
            d = math.hypot((x - w / 2 + 0.5) / (w / 2), (y - h / 2 + 0.5) / (h / 2)) / k
            step = int((1 - d) * 5 + (x + y) % 2 * 0.4)
            return None if d >= 1 or step < 1 else (colours[0] if step > 2 else colours[1], round(strong * step / 4 * k))
        return painted(w, h, dot)
    return frame


def over(*layers: tuple[Image.Image, int, int], size: tuple[int, int]) -> Image.Image:
    out = Image.new("RGBA", size, CLEAR)
    for img, x, y in layers:
        out.alpha_composite(img, (x, y))
    return out


def fog(w: int, h: int, strong: int, seed: int, shapes: Image.Image | None = None) -> Callable[[float], Image.Image]:
    """Flat banks across the whole width, thickest low down, sliding a little and back; it meets itself at the sides."""
    rng, pale = random.Random(seed), RAMPS["ash"]
    banks = [(rng.randrange(h), rng.random(), rng.randrange(2, 4), rng.randrange(1, 3)) for _ in range(h // 4)]

    def frame(t: float) -> Image.Image:
        def dot(x: int, y: int) -> tuple[Rgb, int] | None:
            a = 0.35 + 0.4 * y / h
            for by, turn, deep, n in banks:
                if abs(y - by) <= deep * (0.6 + 0.4 * math.sin(2 * math.pi * (n * x / w + turn)) + 0.25 * wave(t + turn)):
                    a += 0.18
            a *= min(1, (y + 1) / 5 + 0.1 * math.sin(2 * math.pi * 2 * x / w))
            return pale[3 if a > 0.7 else 2], round(strong * min(max(a, 0), 1))
        img = painted(w, h, dot)
        return over((shapes, 0, 0), (img, 0, 0), size=(w, h)) if shapes else img
    return frame


def blown(w: int, h: int, n: int, seed: int) -> Callable[[float], Image.Image]:
    """Flecks of ash going level, each a whole number of times across in one loop, so that the tile meets itself."""
    rng = random.Random(seed)
    flecks = [(rng.randrange(w), rng.randrange(h), rng.choice((1, 1, 2)), rng.choice((1, 2, 3))) for _ in range(n)]

    def frame(t: float) -> Image.Image:
        img = Image.new("RGBA", (w, h), CLEAR)
        for x, y, speed, long in flecks:
            for i in range(long * speed):
                at = (int(x - t * speed * w / 2 * 2 + i) % w, int(y + 1.5 * wave(t + x / w)) % h)
                img.putpixel(at, (*RAMPS["ash"][3 if i == 0 else 1], 230 if i == 0 else 150))
        return img
    return frame


def sky(w: int, h: int, stars: int) -> Callable[[float], Image.Image]:
    rng, night = random.Random(5), ((14, 18, 34), (20, 26, 46), (30, 38, 60))
    spots = [(rng.randrange(w), int(h * 0.92 * rng.random()), rng.random()) for _ in range(stars)]

    def frame(t: float) -> Image.Image:
        img = painted(w, h, lambda x, y: (night[min(int((y + (x + y) % 2) / h * 3), 2)], 255))
        for i, (x, y, turn) in enumerate(spots):
            k = 0.85 + 0.15 * wave(t + turn) if i % 5 == 0 else 0.9 if i % 3 == 0 else 0.6
            img.putpixel((x, y), (round(225 * k), round(230 * k), round(240 * k), 255))
        return img
    return frame


def crack(w: int, h: int, wide: float, seed: int) -> list[tuple[int, int, int]]:
    """A jagged line from side to side: for each column, the middle row and half how deep it is there."""
    rng, y, out = random.Random(seed), h / 2, list[tuple[int, int, int]]()
    for x in range(w):
        y = min(max(y + rng.choice((-1, -0.5, 0, 0.5, 1)), h * 0.3), h * 0.7)
        out.append((x, round(y), round(wide * math.sin(math.pi * (x + 0.5) / w) ** 0.5 * rng.uniform(0.7, 1.1))))
    return out


def cracked(w: int, h: int, wide: float, seed: int, heart: Sequence[Rgb], lip: Rgb) -> Image.Image:
    img = Image.new("RGBA", (w, h), CLEAR)
    draw = ImageDraw.Draw(img)
    for x, y, half in crack(w, h, wide, seed):
        draw.line((x, y - half - 1, x, y + half + 1), fill=(*lip, 255))
        for j in range(-half, half + 1):
            img.putpixel((x, y + j), (*heart[min(abs(j) * len(heart) // (half + 1), len(heart) - 1)], 255))
    return img


def ridges(w: int, h: int, crests: Sequence[tuple[int, int, int]], ramp: Sequence[Rgb], seed: int) -> Image.Image:
    """Blown dunes, (where the crest is, how long, how high) each, the far ones first: a long slope up to a crest the wind has
    sharpened, a short steep fall behind it in its own shade, and ripples. It meets itself at the sides."""
    rng = random.Random(seed)
    grain = [[rng.random() for _ in range(w)] for _ in range(h)]

    def dot(x: int, y: int) -> tuple[Rgb, int] | None:
        up, best = h - 1 - y, None
        for crest, long, tall in crests:
            off = (x - crest + w // 2) % w - w // 2
            k = 1 + off / (0.68 * long) if off < 0 else 1 - off / (0.32 * long)
            top = round(tall * (k * k * (3 - 2 * k) if off >= 0 else k ** 1.6)) if k > 0 else 0
            if up >= top:
                continue
            down = top - 1 - up
            shade = -down * 0.9 + 1.5 * math.sin(down * 0.8)
            if off > shade:
                tone = 1 if off > shade + 1 or grain[y][x] < 0.5 else 2
            else:
                tone = 3 if down == 0 or (down % 5 == 3 and grain[y][x] < 0.14) else 2
            best = ramp[tone], 255
        return best
    return painted(w, h, dot)


def trodden(w: int, h: int, wide: float, seed: int) -> Image.Image:
    """A way worn in the mud that leaves a level line at one side, goes round under what is in the middle and comes back to
    it: bare and dark down its middle, a pale lip of pushed-up ash, and footprints."""
    rng, img = random.Random(seed), Image.new("RGBA", (w, h), CLEAR)
    deep, mud = h - 2 * wide - 2, RAMPS["mud"]

    def line(x: float) -> float:
        k = min(max(min(x, w - 1 - x) / (w * 0.36), 0), 1)
        return wide + deep * k * k * (3 - 2 * k) + 0.7 * math.sin(x / 7)
    run = [(x / 2, line(x / 2)) for x in range(2 * w)]
    for y in range(h):
        for x in range(w):
            d = min(math.hypot(x - a, (y - b) * 1.25) for a, b in run) + rng.uniform(-0.5, 0.5)
            if d < wide + 1:
                tone = RAMPS["ash"][1] if d >= wide else mud[3] if d > wide * 0.6 or rng.random() < 0.15 else mud[2]
                img.putpixel((x, y), (*tone, 255 if d < wide else 130))
    for i, x in enumerate(range(3, w - 3, 5)):
        y = round(line(x)) + (1 if i % 2 else -1)
        img.paste((*mud[1], 255), (x, y, x + 2, y + 1))
    return img


def marks(w: int, h: int, lines: Sequence[int], colours: tuple[str, str], broken: float, seed: int) -> Image.Image:
    """Lines along the ground, dark in the groove and light on the near lip, wandering a pixel."""
    rng, img = random.Random(seed), Image.new("RGBA", (w, h), CLEAR)
    for top in lines:
        for x in range(w):
            y = top + round(0.8 * math.sin(x / 9 + top))
            if rng.random() >= broken:
                img.putpixel((x, y), (*INKS[colours[0]], 200))
                img.putpixel((x, y + 1), (*INKS[colours[1]], 170))
    return img


def silhouettes() -> Image.Image:
    """Three boar, side on, as dark shapes with no detail."""
    img = Image.new("RGBA", (96, 40), CLEAR)
    draw = ImageDraw.Draw(img)
    for x, y in ((12, 17), (40, 13), (68, 19)):
        draw.ellipse((x, y, x + 16, y + 9), fill=(58, 62, 68, 255))
        draw.polygon(((x + 1, y + 2), (x - 5, y + 7), (x - 4, y + 9), (x + 4, y + 9)), fill=(58, 62, 68, 255))
        for leg in (3, 6, 11, 14):
            draw.line((x + leg, y + 8, x + leg, y + 13), fill=(58, 62, 68, 255))
    return img
