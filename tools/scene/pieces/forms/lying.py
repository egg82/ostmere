"""Patches of another ground that lie on the town's: cleaner, wet, or under pale ash. Each is laid by the grounds' own code
from their own materials (materials.toml), so its edge is the one that a pack drew."""
from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence

from PIL import Image, ImageFilter

from draw import kit
from draw.hoar import FROST, WASH, broken
from grounds import lay, worn
from pieces.forms.drawn import over, painted
from pieces.ops import CLEAR, Px, mul, remap
from pieces.palette import RAMPS, Rgb
from pieces.recipe import States

Corners = list[tuple[int, int]]
HAND = ("..#.#....", "#.#.#.#..", "#.#.#.#..", "#.#.#.#.#", "#######.#", "########.", ".######..", ".#####...")
"""A print in the ash, as big as the people's hands."""
SOAK = 4
"""How far in from its edge wet ground is thinner, at the packs' 1x."""


def _patch(w: int, h: int, of: str, area: Corners, **more: int | bool) -> Image.Image:
    """One area of a material at 1x, clear round it. Its corners are at the scene's 2x, as a ground's are."""
    shape = {"of": of, "worn": True, "area": area, **more}
    return kit.resize(worn.over((w * 2, h * 2), {"floor": "ash", "shapes": [shape]}), (w, h))


def _round(w: int, h: int, seed: int, much: float = 1.0) -> Corners:
    """An uneven round about the middle of a canvas at 1x, squarer than an oval as the packs' own patches are, and `much` of
    the most that leaves the canvas's border clear."""
    rng, out = random.Random(seed), Corners()
    for n in range(26):
        c, s = math.cos(math.tau * n / 26), math.sin(math.tau * n / 26)
        k = much * rng.uniform(0.86, 1)
        out.append((round(w + math.copysign(abs(c) ** 0.75, c) * (w - 7) * k), round(h + math.copysign(abs(s) ** 0.75, s) * (h - 7) * k)))
    return out


def clean_ground_ring(_: Sequence[Image.Image]) -> States:
    outer, inner = _round(56, 32, 3), _round(56, 32, 4, 0.5)
    hoop = [*outer, outer[0], inner[0], *inner[::-1]]
    return {"patch": _patch(56, 32, "earth", outer, built=True), "ring": _patch(56, 32, "earth", hoop, built=True)}


def _frost(w: int, h: int, seed: int) -> Image.Image:
    """Frost in patches that stops short of the warm ground in the middle, and is gone again before the canvas is."""
    rng = random.Random(seed)
    patches = broken((w, h), (11, 6), rng, 95).tobytes()

    def dot(x: int, y: int) -> tuple[Rgb, int] | None:
        d, roll = math.hypot((x - w / 2 + 0.5) / (w / 2), (y - h / 2 + 0.5) / (h / 2)), rng.random()
        held = patches[y * w + x] / 255 * min((d - 0.66) * 6, (min(x, w - 1 - x) + 1) / 12, (min(y, h - 1 - y) + 1) / 5, 1)
        return None if held <= 0.12 else (FROST, 150) if roll < held * 0.5 else (WASH, int(held * 7) * 9)
    return painted(w, h, dot)


def wet_ground(_: Sequence[Image.Image]) -> States:
    """`round_roof` is laid with its middle on the foot of the wall, so it is clear above that and dry in under the roof."""
    foot = [(20, 34), (78, 34), (84, 42), (156, 42), (162, 34), (220, 34), (218, 50), (196, 62), (150, 69), (90, 69), (44, 62), (22, 50)]
    warm = over((_frost(92, 34, 5), 0, 0), (_patch(60, 24, "mire", _round(60, 24, 8), built=True), 16, 5), size=(92, 34))
    return {"patch": _patch(72, 16, "mire", _round(72, 16, 6), built=True), "round_roof": _soaked(_patch(120, 40, "mire", foot)), "warm_ring": warm}


def _soaked(patch: Image.Image) -> Image.Image:
    """The ash itself gone dark with wet: thin enough to see the ground through, and thinner to its edge until it is gone."""
    alpha, rng = patch.getchannel("A"), random.Random(9)
    reach = kit.point(alpha, lambda a: 255 if a else 0).filter(ImageFilter.BoxBlur(SOAK)).tobytes()

    def dot(x: int, y: int, p: Px) -> Px:
        deep = (reach[y * patch.width + x] / 255 - 0.5) * 2
        return (*p[:3], 170) if rng.random() < deep * 1.6 else CLEAR
    return remap(patch, dot)


def trampled(w: int, h: int, of: str, seed: int, scatter: int) -> Image.Image:
    """Ash that feet or bodies have pressed: it has no edge, but goes out in single pixels as the town's paths do."""
    return _patch(w, h, of, _round(w, h, seed, 0.8), built=True, scatter=scatter)


def wolf_low(_: Sequence[Image.Image]) -> States:
    return {f"_place_{n}": trampled(36, 18, "trodden", 10 + n, 8) for n in (1, 2, 3)} | {"_deep": trampled(26, 12, "dark", 17, 6)}


def fine_ash(_: Sequence[Image.Image]) -> States:
    dust = _patch(44, 26, "pale", _round(44, 26, 7), built=True, scatter=4)
    hand = mul(_patch(26, 18, "pale", _round(26, 18, 7), built=True, scatter=2), 0.88, 0.88, 0.9)
    for y, row in enumerate(HAND):
        for x, dot in enumerate(row):
            if dot == "#":
                hand.putpixel((x + 9, y + 5), (*RAMPS["stone"][1], 255))
    return {"dust": dust, "hand": hand, "tile": kit.resize(lay.fill((64, 64), "pale", 9), (32, 32)), "heap": _heap()}


def _heap() -> Image.Image:
    """A low heap, lit from the left and dark along its foot."""
    tops = (6, 5, 4, 3, 2, 1, 1, 0, 0, 1, 1, 2, 3, 3, 4, 5, 5, 6)
    ash = RAMPS["ash"]

    def dot(x: int, y: int) -> tuple[Rgb, int] | None:
        down = y - tops[x]
        return None if down < 0 else (ash[1 if y == 6 or (x > 12 and down) else 3 if x < 10 and down < 2 else 2], 255)
    return painted(18, 7, dot)


ALL: dict[str, Callable[[Sequence[Image.Image]], States]] = {f.__name__: f for f in (clean_ground_ring, wet_ground, fine_ash, wolf_low)}
