"""Things made of light, smoke, water and ash, drawn whole. What moves is a loop: `<name>_1` to `<name>_8`, each frame worked
out from its place in the circle so the last runs into the first, and `<name>_still` for somebody who wants no movement.
Everything that swells or dims does it once a loop, far under three times a second. Ground marks and films are part clear
and lie on whatever ground the scene has."""
from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence

from PIL import Image, ImageDraw

from draw import kit
from pieces.ops import CLEAR, swap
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


def patch(w: int, h: int, colours: Sequence[Rgb], strong: int, seed: int, hole: float = 0.0) -> Image.Image:
    """An oval on the ground, its edge broken into single pixels; `hole` is how much of its middle is left out."""
    rng = random.Random(seed)

    def dot(x: int, y: int) -> tuple[Rgb, int] | None:
        d = math.hypot((x - w / 2 + 0.5) / (w / 2), (y - h / 2 + 0.5) / (h / 2))
        edge = min((1 - d) * 5, (d - hole) * 5 if hole else 9)
        return (rng.choice(colours), strong) if rng.random() < edge else None
    return painted(w, h, dot)


def speckle(w: int, h: int, colours: Sequence[Rgb], share: float, strong: int, seed: int) -> Image.Image:
    rng = random.Random(seed)
    return painted(w, h, lambda x, y: (rng.choice(colours), strong) if rng.random() < share else None)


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


def dunes(w: int, h: int, humps: Sequence[tuple[int, int, int]], ramp: Sequence[Rgb], sharp: float) -> Image.Image:
    """Low ridges, (middle, half its length, height) each, lit along the top and shaded down the far slope."""
    def dot(x: int, y: int) -> tuple[Rgb, int] | None:
        best: tuple[Rgb, int] | None = None
        for mid, half, tall in humps:
            d = abs(x - mid) / half
            top = h - round(tall * max(1 - d, 0) ** sharp) if d < 1 else h
            if y >= top:
                best = (ramp[3 if y == top else 2 if x < mid + (y - top) else 1], 255)
        return best
    return painted(w, h, dot)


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


def clean_ground_ring(_: Sequence[Image.Image]) -> States:
    bare = [INKS["brownstone2"], INKS["brownstone3"]]
    return {"patch": patch(34, 20, bare, 120, 2), "ring": patch(56, 32, bare, 120, 3, 0.55)}


def wet_wood(_: Sequence[Image.Image]) -> States:
    """A film to lay over the wall's own wood, and the drips off its foot."""
    rng = random.Random(4)
    streak = [rng.randrange(60, 150) for _ in range(32)]
    drops = [(rng.randrange(32), rng.random()) for _ in range(6)]

    def drip(t: float) -> Image.Image:
        img = Image.new("RGBA", (32, 12), CLEAR)
        for x, turn in drops:
            y = int(((t + turn) % 1) ** 2 * 12)
            img.putpixel((x, y), (*INKS["frost"], 230))
            img.putpixel((x, max(y - 1, 0)), (*INKS["water"], 200))
        return img
    return {"film": painted(32, 32, lambda x, y: ((22, 30, 42), streak[x]))} | loop("drips", drip)


def wet_ground(_: Sequence[Image.Image]) -> States:
    dark = [(28, 26, 30), (34, 32, 36)]
    return {"patch": patch(72, 16, dark, 150, 6), "round_roof": patch(120, 40, dark, 140, 7, 0.6)}


def fine_ash(_: Sequence[Image.Image]) -> States:
    pale = [RAMPS["ash"][3], INKS["white"], RAMPS["ash"][2]]
    film = patch(44, 26, pale, 200, 8)
    hand = film.copy()
    draw = ImageDraw.Draw(hand)
    draw.ellipse((18, 11, 25, 18), fill=CLEAR)
    for x, y, long in ((17, 7, 5), (20, 5, 7), (22, 5, 7), (25, 7, 5)):
        draw.line((x, y, x, y + long), fill=CLEAR)
    draw.line((26, 14, 29, 11), fill=CLEAR)
    return {"dust": film, "hand": hand, "tile": speckle(32, 32, pale, 0.22, 200, 9),
            "heap": dunes(18, 7, [(9, 9, 7)], RAMPS["ash"][:1] + RAMPS["ash"][2:] + (INKS["white"],), 0.8)}


def straight_smoke(_: Sequence[Image.Image]) -> States:
    return loop("smoke", plume(18, 84, "lead", (2.5, 6), 16, 215, 0.4))


def clear_night_sky(_: Sequence[Image.Image]) -> States:
    soft = painted(20, 7, lambda x, y: ((10, 12, 20), 110) if math.hypot((x - 9.5) / 10, (y - 3) / 3.5) < 1 else None)
    return loop("few_stars", sky(160, 64, 14)) | loop("stars", sky(160, 64, 130)) | {
        "shadow": soft, "wide_shadow": kit.resize(soft, (44, 11))}


def frost_and_rime(_: Sequence[Image.Image]) -> States:
    white = [INKS["frost"], INKS["white"], RAMPS["frost"][2]]
    rng = random.Random(11)
    deep = [rng.choice((1, 2, 2, 3)) for _ in range(48)]
    return {"ground": speckle(48, 48, white, 0.2, 220, 12), "ring": patch(110, 64, white, 190, 13, 0.62),
            "edge": painted(48, 4, lambda x, y: (white[(x + y) % 3], 235) if y < deep[x] else None),
            "post": painted(5, 24, lambda x, y: (white[(x * 2 + y) % 3], 235) if y < 2 or x < 1 + (y * 7 % 3) // 2 else None)}


def crop_strip(_: Sequence[Image.Image]) -> States:
    def band(ramp: str, tall: int, seed: int) -> Image.Image:
        rng, shades = random.Random(seed), RAMPS[ramp]
        tops = [rng.randrange(tall // 2 + 1) for _ in range(64)]
        return painted(64, tall + 8, lambda x, y: None if y < tops[x] else (
            shades[3 if y == tops[x] else 2 if (x + y // 3) % 3 else 1] if y < tall + 5 else RAMPS["earth"][(x // 2 + y) % 2 + 1], 255))
    return {"green": band("green", 7, 14), "cut": band("dead", 2, 15)}


def meat_strips(_: Sequence[Image.Image]) -> States:
    rng, red = random.Random(16), RAMPS["dried"]
    long = [rng.randrange(8, 12) for _ in range(8)]

    def dot(x: int, y: int) -> tuple[Rgb, int] | None:
        i, j = divmod(x - 2, 5)
        if y == 0:
            return INKS["cord"], 255
        return (red[(0, 3, 2)[j] if y < long[i] else 0], 255) if 0 <= i < 8 and j < 3 and y <= long[i] else None
    return {"line": painted(44, 13, dot)}


def night_road(_: Sequence[Image.Image]) -> States:
    """From wide at the door to narrow where it stops, to lay on the night's own ground."""
    rng = random.Random(17)

    def dot(x: int, y: int) -> tuple[Rgb, int] | None:
        half = 4 + 16 * (y / 79) ** 1.4
        off = abs(x - 24 - 5 * math.sin(y / 17) * (1 - y / 79))
        return ((150, 160, 178), 105 if (x * 3 + y) % 7 else 80) if off < half - rng.random() * 2 else None
    return {"road": painted(48, 80, dot)}


def drag_marks(_: Sequence[Image.Image]) -> States:
    return {"dragged": marks(72, 14, (3, 5, 8), ("stonedark", "ash"), 0.15, 18), "wheels": marks(96, 16, (3, 11), ("stonedark", "ash"), 0.05, 19),
            "scraped": marks(56, 6, (2,), ("mud", "ash"), 0.0, 20), "worn": patch(96, 9, [RAMPS["ash"][1], RAMPS["ash"][0]], 150, 21),
            "flat_place": patch(40, 20, [RAMPS["ash"][3]], 130, 22)}


def ash_film(_: Sequence[Image.Image]) -> States:
    grey = [RAMPS["ash"][2], RAMPS["ash"][1]]
    return {"film": painted(48, 16, lambda x, y: (grey[(x + y * 3) % 5 == 0], 215 if y < 2 else 125))}


def thin_smoke(_: Sequence[Image.Image]) -> States:
    return (loop("far", plume(8, 48, "frost", (0.8, 2), 14, 150, 0.6)) | loop("thin", plume(12, 52, "lead", (1, 3.4), 13, 190, 1.6, 2, 2))
            | loop("inside_walls", plume(44, 40, "lead", (4, 9), 11, 170, 4, 0, 3)))


def fog_layers(_: Sequence[Image.Image]) -> States:
    return loop("thick", fog(96, 48, 250, 23)) | loop("thin", fog(96, 40, 120, 24)) | loop("shapes", fog(96, 40, 190, 25, silhouettes()))


def steam(_: Sequence[Image.Image]) -> States:
    return (loop("hill", plume(14, 44, "white", (1.2, 4), 12, 200, 1.5, 2, 4)) | loop("column", plume(16, 80, "white", (2.5, 5), 18, 230, 0.5, 0, 5))
            | loop("flat", fog(96, 10, 235, 26)) | loop("logs", plume(48, 22, "white", (1.5, 4), 9, 170, 9, 0, 6)))


def blown_ash(_: Sequence[Image.Image]) -> States:
    return loop("blown", blown(96, 64, 46, 27))


def hot_pool(parts: Sequence[Image.Image]) -> States:
    pool = swap(parts[0], "blue", "dullteal") if parts else Image.new("RGBA", (48, 36), CLEAR)
    puff = plume(40, 30, "white", (1.5, 5), 10, 190, 7, 0, 7)
    return loop("pool", lambda t: over((pool, 0, 14), (puff(t), 4, 0), size=(48, 50))) | {
        "crack": cracked(34, 9, 1, 28, [INKS["black"]], INKS["stonedark"])}


def far_glows(_: Sequence[Image.Image]) -> States:
    red, amber = (RAMPS["ember"][1], RAMPS["ember"][0]), (RAMPS["ember"][2], RAMPS["ember"][1])
    small, wide = flame(7, 11), glow(44, 26, amber, 190)

    def fire(t: float) -> Image.Image:
        img = over((wide(t), 0, 2), (small(t), 18, 9), size=(44, 28))
        draw = ImageDraw.Draw(img)
        for x, tall in ((9, 11), (30, 12), (36, 10)):
            draw.rectangle((x, 21 - tall + 3, x + 3, 21), fill=(24, 20, 24, 255))
            draw.rectangle((x + 1, 21 - tall, x + 2, 21 - tall + 2), fill=(24, 20, 24, 255))
        return img

    def moving(t: float) -> Image.Image:
        return over((glow(76, 34, (INKS["glow"], INKS["flame"]), 190, 0.08)(t), 10 + round(7 * wave(t)), 0), size=(96, 34))
    return loop("red", glow(40, 12, red, 210)) | loop("fire", fire) | loop("wide", moving)


def scorch_mark(_: Sequence[Image.Image]) -> States:
    return {"mark": over((patch(26, 14, [RAMPS["tan"][1], RAMPS["tan"][2]], 200, 30), 0, 0),
                         (patch(18, 9, [RAMPS["char"][0], RAMPS["char"][1]], 255, 31), 4, 2), size=(26, 14))}


def ground_crack(_: Sequence[Image.Image]) -> States:
    hot, dark = RAMPS["ember"], RAMPS["char"]

    def lit(t: float) -> Image.Image:
        halo = glow(96, 26, (hot[2], hot[1]), 120, 0.15)(t)
        return over((halo, 0, 0), (cracked(96, 26, 2, 32, [hot[3], hot[2], hot[1]], dark[0]), 0, 0), size=(96, 26))

    def dull(t: float) -> Image.Image:
        pit = cracked(96, 40, 9, 33, [hot[0], dark[0], dark[0], dark[1]], RAMPS["earth"][2])
        return over((pit, 0, 0), (glow(70, 10, (hot[1], hot[0]), 150, 0.15)(t), 13, 15), size=(96, 40))
    vapour = plume(80, 36, "white", (2, 6), 11, 170, 16, 0, 8)
    pit = cracked(96, 40, 9, 33, [dark[0], dark[0], dark[1]], RAMPS["earth"][2])
    return (loop("lit", lit) | {"shut": cracked(96, 26, 0, 32, [dark[0]], RAMPS["earth"][0])} | loop("burst_dull", dull)
            | loop("burst", lambda t: over((pit, 0, 16), (vapour(t), 8, 0), size=(96, 56))))


def ashed_causeway(_: Sequence[Image.Image]) -> States:
    """Drifts to lay over the causeway's own stones, and the trodden way round one."""
    ash = [RAMPS["ash"][2], RAMPS["ash"][2], RAMPS["ash"][3], RAMPS["ash"][1]]
    drift = over((patch(80, 26, ash, 250, 34), 0, 2), (patch(52, 14, [RAMPS["ash"][3], INKS["white"]], 230, 35), 10, 3), size=(80, 30))
    return {"drift": drift, "way_round": patch(104, 44, [RAMPS["mud"][3], RAMPS["mud"][2]], 190, 36, 0.8)}


def round_bare_patch(_: Sequence[Image.Image]) -> States:
    return {"patch": patch(28, 18, [RAMPS["char"][1], RAMPS["char"][2]], 255, 37)}


def crusted_ash(_: Sequence[Image.Image]) -> States:
    """A tile that meets itself: plates of pale crust with dark breaks between; `shine` is the same under a lamp."""
    rng = random.Random(38)
    seeds = [(rng.randrange(48), rng.randrange(48)) for _ in range(16)]

    def tile(top: str) -> Image.Image:
        def dot(x: int, y: int) -> tuple[Rgb, int]:
            far = sorted(math.hypot(min(abs(x - a), 48 - abs(x - a)), 1.6 * min(abs(y - b), 48 - abs(y - b))) for a, b in seeds)
            gap = far[1] - far[0]
            return (RAMPS["ash"][0] if gap < 1 else INKS[top] if gap < 2.4 else RAMPS["ash"][3 if (x * 5 + y * 3) % 11 else 2]), 255
        return painted(48, 48, dot)
    return {"tile": tile("wool"), "shine": tile("white")}


def red_line(_: Sequence[Image.Image]) -> States:
    hot = RAMPS["ember"]

    def night(t: float) -> Image.Image:
        k = 0.88 + 0.12 * wave(t)
        return painted(160, 9, lambda x, y: (hot[2] if y == 7 else hot[1], round((255 if y >= 7 else 26 * y) * k)))
    return loop("night", night) | {"day": painted(160, 2, lambda x, y: (RAMPS["red"][3], 120))}


def ash_dunes(_: Sequence[Image.Image]) -> States:
    grey, dark = RAMPS["ash"], [(16, 18, 26), (22, 25, 34), (30, 34, 44), (52, 58, 70)]
    far = [(20, 34, 7), (62, 30, 10), (104, 38, 8), (146, 30, 11)]
    near = [(18, 30, 15), (56, 34, 20), (92, 26, 14)]
    return {"horizon": dunes(160, 12, far, grey, 1.1), "horizon_night": dunes(160, 12, far, dark, 1.1), "road": dunes(112, 22, near, grey, 1.4),
            "road_night": dunes(112, 22, near, dark, 1.4), "low": dunes(96, 8, [(24, 28, 5), (62, 34, 7)], grey, 0.8)}


def burning_stick(_: Sequence[Image.Image]) -> States:
    """The flame only, as steps for the recipe to set on the stick."""
    return {f"_{n}": img for n, img in loop("flame", flame(6, 10)).items()}


ALL: dict[str, Callable[[Sequence[Image.Image]], States]] = {f.__name__: f for f in (
    clean_ground_ring, wet_wood, wet_ground, fine_ash, straight_smoke, clear_night_sky, frost_and_rime, crop_strip, meat_strips,
    night_road, drag_marks, ash_film, thin_smoke, fog_layers, steam, blown_ash, hot_pool, far_glows, scorch_mark, ground_crack,
    ashed_causeway, round_bare_patch, crusted_ash, red_line, ash_dunes, burning_stick)}
