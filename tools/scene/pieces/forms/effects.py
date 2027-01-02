"""Things made of light, smoke, water and ash, drawn whole. What moves is a loop: `<name>_1` to `<name>_8`, each frame worked
out from its place in the circle so the last runs into the first, and `<name>_still` for somebody who wants no movement.
Everything that swells or dims does it once a loop, far under three times a second. Ground marks and films are part clear
and lie on whatever ground the scene has."""
from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence

from PIL import Image, ImageDraw

from draw import kit, smoke
from pieces import today
from pieces.forms import camp
from pieces.forms.covers import blown_cover, fog_covers, star_cover
from pieces.forms import drawn
from pieces.forms.drawn import (
    blown, cracked, flame, fog, glow, loop, marks, over, pack_smoke, painted, patch, plume, ridges, silhouettes, sky, trodden,
    wave)
from pieces.forms.frost import FIRE, STONE, film, rime
from pieces.forms.late import made as late, vapours
from pieces.forms.late.roof_caps import roof_caps
from pieces.forms.land import road_crust, short_drying_wall
from pieces.forms.tracks import scraped
from pieces.ops import CLEAR, mul, remap, trim
from pieces.palette import INKS, RAMPS, Rgb
from pieces.recipe import MARK, States, lit


def _wetted(img: Image.Image) -> Image.Image:
    return mul(img, 0.55, 0.6, 0.75)


def _rail() -> dict[str, Image.Image]:
    return {state: camp.drying(state) for state in ("bare", "drying")}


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


def straight_smoke(_: Sequence[Image.Image]) -> States:
    """The first camp's fire on a burned patch, and from it the packs' own puffs one over another, to the left and the right,
    wider and thinner the higher they are. A loop lifts each by four places, and every fourth is alike, so the last frame runs into the first."""
    own, count = [mul(p, 0.66, 0.7, 0.78) for p in smoke.puffs()], 14
    fire = camp.burned_patch()

    def frame(t: float) -> Image.Image:
        whole = Image.new("RGBA", (18, 84), CLEAR)
        for i in reversed(range(-4, count)):
            up = (i + 4 * t) / count
            puff = own[0 if up < 0.3 else 1 if up < 0.6 else 2]
            lean, broad = ((-1, 1), (0.7, 0.8), (-0.2, 1.15), (1, 0.9))[i % 4]
            wide = round((8 + 6 * min(max(up, 0) * 1.4, 1)) * broad)
            puff = kit.resize(puff, (wide, round(wide * 0.7)))
            side = lean * (1 + 2 * max(up, 0))
            whole.alpha_composite(puff, (round(9 + side - wide / 2), max(round(78 - up * 78), 0)))
        thin = remap(whole, lambda x, y, p: (p[0], p[1], p[2], round(p[3] * min(0.85, y / 50))))
        return over((thin, 12, 0), (fire, 0, 61), size=(fire.width, 61 + fire.height))
    return loop("smoke", frame)


def clear_night_sky(_: Sequence[Image.Image]) -> States:
    soft = painted(20, 7, lambda x, y: ((10, 12, 20), 110) if math.hypot((x - 9.5) / 10, (y - 3) / 3.5) < 1 else None)
    wide = kit.resize(soft, (44, 11))
    return loop("few_stars", sky(160, 64, 14)) | loop("stars", sky(160, 64, 130)) | {
        "shadow": soft, "wide_shadow": wide} | star_cover()


def frost_and_rime(_: Sequence[Image.Image]) -> States:
    white = [INKS["frost"], INKS["white"], RAMPS["frost"][2]]
    rng = random.Random(11)
    deep = [rng.choice((1, 2, 2, 3)) for _ in range(48)]
    return {"ground": film(FIRE), "ring": film(STONE), "stones": rime(STONE),
            "edge": painted(48, 4, lambda x, y: (white[(x + y) % 3], 235) if y < deep[x] else None),
            "post": painted(5, 24, lambda x, y: (white[(x * 2 + y) % 3], 235) if y < 2 or x < 1 + (y * 7 % 3) // 2 else None)}


def _warm(wisps: Callable[[float], Image.Image]) -> Callable[[float], Image.Image]:
    """Wet bare ground with steam going up from it, and the lines that were dragged to it."""
    lines = over((scraped(34, 16, ((0, 14), (16, 8), (33, 1)), 1, 41), 46, 34), (scraped(14, 14, ((11, 0), (7, 7), (1, 13)), 1, 42), 24, 42), size=(84, 56))
    wet = over((patch(52, 20, [RAMPS["earth"][1], RAMPS["mud"][2]], 190, 22), 16, 26), (patch(34, 11, [RAMPS["earth"][0], RAMPS["mud"][1]], 200, 23), 25, 31), size=(84, 56))
    return lambda t: over((lines, 0, 0), (wet, 0, 0), (wisps(t), 18, 0), size=(84, 56))


def drag_marks(parts: Sequence[Image.Image]) -> States:
    flat = patch(34, 14, [RAMPS["mud"][2], RAMPS["mud"][3], RAMPS["ash"][0]], 190, 18)
    gone = scraped(84, 22, ((2, 17), (30, 16), (56, 10), (83, 2)), 2.8, 18, True)
    return {"dragged": over((gone, 22, 0), (flat, 0, 11), size=(106, 24)), "wheels": marks(96, 16, (3, 11), ("stonedark", "ash"), 0.05, 19),
            "scraped": scraped(112, 9, ((1, 4), (30, 3), (64, 5), (110, 4)), 0.9, 20), "worn": patch(96, 9, [RAMPS["ash"][1], RAMPS["ash"][0]], 150, 21),
            } | loop("flat_place", _warm(pack_smoke(parts[0], "white", 48, 40, ((1, 4, 14, 38), (1, 4, 25, 40), (1, 4, 35, 37), (1, 4, 16, 25), (1, 4, 27, 27), (1, 4, 34, 24), (1, 4, 24, 14)))))


def thin_smoke(parts: Sequence[Image.Image]) -> States:
    far = pack_smoke(parts[0], "frost", 8, 52, [(1, 4, 4, 52 - 12 * i) for i in range(4)])
    made = loop("far", far) | vapours.thin_smoke() | {"_was": plume(12, 52, "lead", (1, 3.4), 13, 190, 1.6, 2, 2)(drawn.STILL / drawn.FRAMES)}
    for name, burning in (("inside_walls", None), ("inside_walls_flame", _low_flame), ("inside_walls_red", _red_inside)):
        made |= _burning_larder(name, parts[0], burning)
    return made


DOORWAY = (14, 63, 17, 16)
"""The burned larder's doorway in the pictures of its smoke, whose foot is the larder's own: as far down as nothing
that is dug before it covers, since what burns is drawn over all that stands."""


def _low_flame(t: float) -> Image.Image:
    return over((flame(6, 9)(t), 11, 7), (flame(4, 6, 5)(t), 7, 10), size=DOORWAY[2:])


def _red_inside(t: float) -> Image.Image:
    """Embers over the floor in there, and their red on what stands behind, less the higher it is."""
    rng, hot, k = random.Random(44), RAMPS["ember"], 0.06 * wave(t)

    def dot(x: int, y: int) -> tuple[Rgb, int] | None:
        up, roll = (DOORWAY[3] - 1 - y) / DOORWAY[3], rng.random()
        if up < 0.1:
            return hot[2 if roll < 0.3 + k else 1], 255
        return (hot[1 if up < 0.22 and roll < 0.4 else 0], 255) if roll < 1.15 - 1.5 * up + k else None
    return painted(*DOORWAY[2:], dot)


def _burning_larder(name: str, sheet: Image.Image, burning: Callable[[float], Image.Image] | None) -> States:
    """Smoke up through the roof and out at the top of the doorway, and what burns in there (None: nothing that shows)."""
    roof = pack_smoke(sheet, "lead", 44, 50, ((0, 0, 12, 50), (1, 0, 31, 50), (1, 0, 20, 38), (1, 0, 33, 32), (2, 0, 24, 22), (2, 0, 34, 14)))
    door = pack_smoke(sheet, "lead", 17, 26, ((2, 0, 9, 18),))
    foot = painted(44, 89, lambda x, y: (INKS["ink"], 1) if y == 88 and x in (0, 43) else None)

    def whole(t: float) -> Image.Image:
        fire = burning(t) if burning else Image.new("RGBA", DOORWAY[2:], CLEAR)
        return over((foot, 0, 0), (fire, *DOORWAY[:2]), (door(t), DOORWAY[0], 50), (roof(t), 0, 0), size=foot.size)
    made = loop(name, whole)
    if not burning:
        return made
    return _lit(made, name)


def fog_layers(_: Sequence[Image.Image]) -> States:
    return (loop("thick", fog(96, 48, 250, 23)) | loop("thin", fog(96, 40, 120, 24)) | loop("shapes", fog(96, 40, 190, 25, silhouettes())) | fog_covers()
            | {"knee_sun": vapours.knee_fog(176), "knee_night": vapours.knee_fog(192)})


def steam(parts: Sequence[Image.Image]) -> States:
    column = pack_smoke(parts[0], "white", 16, 80, ((0, 0, 8, 80), (0, 0, 7, 64), (0, 0, 9, 48), (1, 0, 8, 34), (2, 0, 8, 20)))
    rock = cracked(26, 9, 1.6, 45, [INKS["ink"]], RAMPS["stone"][0])
    return (loop("hill", plume(14, 44, "white", (1.2, 4), 12, 200, 1.5, 2, 4)) | loop("column", column) | loop("far", pack_smoke(parts[0], "white", 8, 28, ((1, 4, 4, 28), (1, 4, 4, 15)))) | loop("crack", lambda t: over((rock, 0, 76), (column(t), 5, 0), size=(26, 85)))
            | vapours.steam() | late.warm_bed(()))


def blown_ash(_: Sequence[Image.Image]) -> States:
    return loop("blown", blown(96, 64, 46, 27)) | blown_cover() | roof_caps()


def hot_pool(parts: Sequence[Image.Image]) -> States:
    return vapours.hot_pool() | {"crack": cracked(34, 9, 1, 28, [INKS["black"]], INKS["stonedark"])}


def _lit(made: States, loop_of: str) -> States:
    """With the marks of a loop in which something burns (recipe.py)."""
    return made | {f"{MARK}{n}": lit(i, None, "red+brown+yellow+light") for n, i in made.items() if n.startswith(f"{loop_of}_")}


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
    return loop("red", glow(40, 12, red, 210)) | _lit(loop("fire", fire), "fire") | loop("wide", moving)


def scorch_mark(_: Sequence[Image.Image]) -> States:
    return {"mark": over((patch(26, 14, [RAMPS["tan"][1], RAMPS["tan"][2]], 200, 30), 0, 0),
                         (patch(18, 9, [RAMPS["char"][0], RAMPS["char"][1]], 255, 31), 4, 2), size=(26, 14))}


def ground_crack(_: Sequence[Image.Image]) -> States:
    hot, dark = RAMPS["ember"], RAMPS["char"]

    def crack(t: float) -> Image.Image:
        halo = glow(96, 26, (hot[2], hot[1]), 120, 0.15)(t)
        return over((halo, 0, 0), (cracked(96, 26, 2, 32, [hot[3], hot[2], hot[1]], dark[0]), 0, 0), size=(96, 26))

    def dull(t: float) -> Image.Image:
        pit = cracked(96, 40, 9, 33, [hot[0], dark[0], dark[0], dark[1]], RAMPS["earth"][2])
        return over((pit, 0, 0), (glow(70, 10, (hot[1], hot[0]), 150, 0.15)(t), 13, 15), size=(96, 40))
    vapour = plume(80, 36, "white", (2, 6), 11, 170, 16, 0, 8)
    pit = cracked(96, 40, 9, 33, [dark[0], dark[0], dark[1]], RAMPS["earth"][2])
    return (_lit(loop("lit", crack), "lit") | {"shut": cracked(96, 26, 0, 32, [dark[0]], RAMPS["earth"][0])} | loop("burst_dull", dull)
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
    return {"tile": tile("wool"), "shine": tile("white"), "road": road_crust("ash"), "road_shine": road_crust("frost")}


def red_line(_: Sequence[Image.Image]) -> States:
    hot = RAMPS["ember"]

    def night(t: float) -> Image.Image:
        k = 0.88 + 0.12 * wave(t)
        return painted(160, 9, lambda x, y: (hot[2] if y == 7 else hot[1], round((255 if y >= 7 else 26 * y) * k)))
    return _lit(loop("night", night), "night") | {"day": painted(160, 2, lambda x, y: (RAMPS["red"][3], 120))}


def ash_dunes(_: Sequence[Image.Image]) -> States:
    grey, dark = RAMPS["ash"], [(16, 18, 26), (22, 25, 34), (30, 34, 44), (88, 96, 110)]
    far = [(30, 90, 8), (78, 84, 10), (128, 96, 9), (52, 80, 6), (102, 76, 7), (156, 84, 6)]
    near = [(48, 70, 13), (86, 80, 18), (62, 64, 8), (98, 40, 5)]
    low = [(30, 70, 6), (74, 80, 7), (52, 60, 4)]
    return {"horizon": ridges(160, 12, far, grey, 39), "horizon_night": ridges(160, 12, far, dark, 39), "road": ridges(112, 22, near, grey, 40),
            "road_night": ridges(112, 22, near, dark, 40), "low": ridges(96, 8, low, grey, 41)}


def burning_stick(_: Sequence[Image.Image]) -> States:
    """The flame only, as steps for the recipe to set on the stick."""
    made = {f"_{n}": img for n, img in loop("flame", flame(6, 10)).items()}
    return _lit(made, "_flame")


ALL: dict[str, Callable[[Sequence[Image.Image]], States]] = {f.__name__: f for f in (
    wet_wood, straight_smoke, clear_night_sky, frost_and_rime,
    drag_marks, thin_smoke, fog_layers, steam, blown_ash, hot_pool, far_glows, scorch_mark, ground_crack,
    ashed_causeway, round_bare_patch, crusted_ash, red_line, ash_dunes, burning_stick)}
