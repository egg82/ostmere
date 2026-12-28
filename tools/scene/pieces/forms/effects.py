"""Things made of light, smoke, water and ash, drawn whole. What moves is a loop: `<name>_1` to `<name>_8`, each frame worked
out from its place in the circle so the last runs into the first, and `<name>_still` for somebody who wants no movement.
Everything that swells or dims does it once a loop, far under three times a second. Ground marks and films are part clear
and lie on whatever ground the scene has."""
from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence

from PIL import Image, ImageDraw

from draw import kit, parts as scenery
from pieces import today
from pieces.forms.covers import blown_cover, fog_covers, star_cover
from pieces.forms.drawn import (
    blown, cracked, dunes, flame, fog, glow, loop, marks, over, painted, patch, plume, ridges, silhouettes, sky, speckle, trodden,
    wave)
from pieces.forms.frost import FIRE, STONE, film, rime
from pieces.forms.land import short_drying_wall
from pieces.ops import CLEAR, mul, swap, trim
from pieces.palette import INKS, RAMPS, Rgb
from pieces.recipe import States


def clean_ground_ring(_: Sequence[Image.Image]) -> States:
    bare = [INKS["brownstone2"], INKS["brownstone3"]]
    return {"patch": patch(56, 32, bare, 50, 3), "ring": patch(56, 32, bare, 120, 3, 0.55)}


def _wetted(img: Image.Image) -> Image.Image:
    return mul(img, 0.55, 0.6, 0.75)


def _rail() -> dict[str, Image.Image]:
    bare, drying = scenery.rack(), scenery.wood_drying()
    drying.alpha_composite(bare)
    return {"bare": bare, "drying": drying}


def wet_rail(state: str) -> Image.Image:
    """The drying rail's own pixels (todays.toml's `opened_drying`), darkened and cooled, cut by the box its states share so
    that the film stands where the rail does. A recipe's `today` calls it: it is at the scene's scale already."""
    made = _rail()
    return _wetted(made[state].crop(today.box(made)))


def wet_short_wall() -> Image.Image:
    """The short drying wall the same way, at the bottom middle of a canvas the size of the rail's film: the record's films
    have one size, and its pixels land where the wall's own do."""
    wall = kit.up(trim(short_drying_wall([])["short"]))
    left, top, right, bottom = today.box(_rail())
    out = Image.new("RGBA", (right - left, bottom - top), CLEAR)
    out.alpha_composite(wall, ((out.width - wall.width) // 2, out.height - wall.height))
    return _wetted(out)


def wet_wood(_: Sequence[Image.Image]) -> States:
    """The drips off the foot of wet wood."""
    rng = random.Random(4)
    drops = [(rng.randrange(32), rng.random()) for _ in range(6)]

    def drip(t: float) -> Image.Image:
        img = Image.new("RGBA", (32, 12), CLEAR)
        for x, turn in drops:
            y = int(((t + turn) % 1) ** 2 * 12)
            img.putpixel((x, y), (*INKS["frost"], 230))
            img.putpixel((x, max(y - 1, 0)), (*INKS["water"], 200))
        return img
    return loop("drips", drip)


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
    wide = kit.resize(soft, (44, 11))
    return loop("few_stars", sky(160, 64, 14)) | loop("stars", sky(160, 64, 130)) | {
        "shadow": soft, "wide_shadow": wide} | star_cover(wide)


def frost_and_rime(_: Sequence[Image.Image]) -> States:
    white = [INKS["frost"], INKS["white"], RAMPS["frost"][2]]
    rng = random.Random(11)
    deep = [rng.choice((1, 2, 2, 3)) for _ in range(48)]
    return {"ground": film(FIRE), "ring": film(STONE), "stones": rime(STONE),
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
    return loop("thick", fog(96, 48, 250, 23)) | loop("thin", fog(96, 40, 120, 24)) | loop("shapes", fog(96, 40, 190, 25, silhouettes())) | fog_covers()


def steam(_: Sequence[Image.Image]) -> States:
    return (loop("hill", plume(14, 44, "white", (1.2, 4), 12, 200, 1.5, 2, 4)) | loop("column", plume(16, 80, "white", (2.5, 5), 18, 230, 0.5, 0, 5))
            | loop("flat", fog(96, 10, 235, 26)) | loop("logs", plume(48, 22, "white", (1.5, 4), 9, 170, 9, 0, 6)))


def blown_ash(_: Sequence[Image.Image]) -> States:
    return loop("blown", blown(96, 64, 46, 27)) | blown_cover()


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
    way = trodden(136, 38, 4, 36)
    return {"drift": drift, "way_round": way, "drift_and_way": over((way, 0, 3), (drift, 28, 0), size=(136, 41))}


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
    grey, dark = RAMPS["ash"], [(16, 18, 26), (22, 25, 34), (30, 34, 44), (88, 96, 110)]
    far = [(30, 90, 8), (78, 84, 10), (128, 96, 9), (52, 80, 6), (102, 76, 7), (156, 84, 6)]
    near = [(48, 70, 13), (86, 80, 18), (62, 64, 8), (98, 40, 5)]
    low = [(30, 70, 6), (74, 80, 7), (52, 60, 4)]
    return {"horizon": ridges(160, 12, far, grey, 39), "horizon_night": ridges(160, 12, far, dark, 39), "road": ridges(112, 22, near, grey, 40),
            "road_night": ridges(112, 22, near, dark, 40), "low": ridges(96, 8, low, grey, 41)}


def burning_stick(_: Sequence[Image.Image]) -> States:
    """The flame only, as steps for the recipe to set on the stick."""
    return {f"_{n}": img for n, img in loop("flame", flame(6, 10)).items()}


ALL: dict[str, Callable[[Sequence[Image.Image]], States]] = {f.__name__: f for f in (
    clean_ground_ring, wet_wood, wet_ground, fine_ash, straight_smoke, clear_night_sky, frost_and_rime, crop_strip, meat_strips,
    night_road, drag_marks, ash_film, thin_smoke, fog_layers, steam, blown_ash, hot_pool, far_glows, scorch_mark, ground_crack,
    ashed_causeway, round_bare_patch, crusted_ash, red_line, ash_dunes, burning_stick)}
