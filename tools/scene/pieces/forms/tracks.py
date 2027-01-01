"""Lines in the ash: paw prints, and what was dragged or scraped along it."""
from __future__ import annotations

import math
import random
from collections.abc import Sequence

from PIL import Image, ImageDraw

from day_four.dayfour_world import KILL, KILL_PRINTS, RING_AT, RING_R, downed_doe
from day_one.dayone_world import PRINTS, behind
from draw import kit
from draw.place import canvas
from pieces.forms.drawn import painted
from pieces.ops import fade, turn, upend
from pieces.palette import INKS, RAMPS, Rgb
from pieces.recipe import drawing

type Path = list[tuple[float, float]]
STRIDE, APART = 13.0, 2.5
"""How far one print is from the next, and from the middle of the line, in the scene's pixels."""


def _paw(east: float, south: float) -> Image.Image:
    """The pad and its toes, pointing the way that the animal went."""
    paw = drawing({"rows": "p.p ppp .p.", "p": "print"})
    if abs(east) <= abs(south):
        return upend(paw) if south > 0 else paw
    west = turn(paw)
    return west.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if east > 0 else west


def trail(path: Path, seed: int) -> Image.Image:
    """Prints left and right of the path in turn, no two steps quite the same."""
    out, rng, side, at = canvas(), random.Random(seed), 1, 0.0
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        length = math.hypot(x1 - x0, y1 - y0)
        east, south = (x1 - x0) / length, (y1 - y0) / length
        while at < length:
            x = x0 + east * at - south * APART * side + rng.uniform(-1, 1)
            y = y0 + south * at + east * APART * side + rng.uniform(-1, 1)
            out.alpha_composite(kit.up(fade(_paw(east, south), rng.uniform(0.7, 0.95))), (round(x / 2) * 2 - 2, round(y / 2) * 2 - 2))
            side, at = -side, at + STRIDE * rng.uniform(0.8, 1.15)
        at -= length
    return out


def scraped(w: int, h: int, line: Sequence[tuple[int, int]], wide: float, seed: int, going: bool = False) -> Image.Image:
    """A groove in the ash along a line: bare ground down its middle, and what was pushed out of it lying pale along its lower
    side, in heaps. `going` is fainter the further right it gets."""
    rng = random.Random(seed)
    run = [(x0 + (x1 - x0) * k / 40, y0 + (y1 - y0) * k / 40) for (x0, y0), (x1, y1) in zip(line, line[1:]) for k in range(40)]
    heaps = [rng.uniform(0.2, 1) for _ in range(w // 4 + 1)]

    def dot(x: int, y: int) -> tuple[Rgb, int] | None:
        near = min(run, key=lambda p: math.hypot(x - p[0], (y - p[1]) * 1.3))
        d, k = math.hypot(x - near[0], (y - near[1]) * 1.3) + rng.uniform(-0.4, 0.4), 1 - 0.85 * x / w if going else 1
        if d <= wide:
            return RAMPS["mud"][2 if rng.random() < 0.7 else 3], round(190 * k)
        return (RAMPS["ash"][2 if rng.random() < 0.6 else 1], round(170 * k)) if y > near[1] and d < wide + 2.4 * heaps[x // 4] else None
    return painted(w, h, dot)


def first() -> Image.Image:
    return trail(PRINTS, 1)


def kill(walls: Image.Image) -> Image.Image:
    """The far end's half-size deer on its side, its legs out along the ash and its flank open to the ribs, and the prints
    that come in to it."""
    out, carcass = trail(KILL_PRINTS, 22), Image.new("RGBA", (50, 22))
    pen = ImageDraw.Draw(carcass)
    pen.ellipse((4, 10, 46, 20), fill=(*INKS["meat0"], 120))
    pen.ellipse((14, 12, 38, 21), fill=(*INKS["meat0"], 170))
    for x, y, end in ((14, 16, 9), (15, 17, 6), (36, 16, 43), (35, 17, 46)):
        pen.line((x, y, end, 18), fill=INKS["deer0"])
        pen.line((x, y + 1, end, 19), fill=INKS["deer1"])
    carcass.alpha_composite(downed_doe(), (4, 5))
    pen.ellipse((20, 7, 30, 14), fill=INKS["meat1"], outline=INKS["meat0"])
    for x in (22, 24, 26, 28):
        pen.line((x, 8, x + 1, 13), fill=INKS["bone3"])
    out.alpha_composite(carcass, (KILL[0] - 21, KILL[1] - 20))
    return behind(out, walls)


def ring() -> Image.Image:
    """Round the scrub's edge."""
    wide, turns = RING_R - 3, [math.tau * n / 8 for n in range(9)]
    return trail([(RING_AT[0] + wide * math.cos(t), RING_AT[1] + wide * 0.55 * math.sin(t)) for t in turns], 1)
