"""What is seen at the camp's edge and past it: a line scored in the ash, and other people's smoke."""
from __future__ import annotations

import random

from PIL import Image

from day_eight.dayeight_world import LINE, SMOKES
from day_one.dayone_world import behind
from draw import kit, smoke
from draw.place import H, W, canvas
from grounds import lay
from pieces.ops import fade, mul
from pieces.palette import RAMPS

HIGH = (17, 24, 14)
"""How many rows each smoke goes up, at the packs' 1x."""
PUFFS = 11


def smokes(walls: Image.Image) -> Image.Image:
    """The packs' puffs one over another, thin at the foot, wider and fainter as they rise and lean with the wind."""
    own, out, rng = [mul(p, 0.72, 0.74, 0.8) for p in smoke.puffs()], canvas(), random.Random(lay.SEED)
    for (x, foot), high in zip(SMOKES, HIGH, strict=True):
        for n in reversed(range(PUFFS)):
            up = n / (PUFFS - 1)
            wide = round(3 + 5 * up)
            puff = kit.up(fade(kit.resize(own[min(2, n * 3 // PUFFS)], (wide, max(2, round(wide * 0.7)))), 0.62 - 0.45 * up))
            east = x // 2 + 5 * up ** 1.5 + rng.uniform(-0.8, 0.8)
            out.alpha_composite(puff, (2 * round(east - wide / 2), 2 * round(foot / 2 - up * high) - puff.height))
    return behind(out, walls)


def scored_line() -> Image.Image:
    """A furrow as wide as a stick, dark, with the ash it threw up along its near side, and lifted here and there."""
    small, rng = Image.new("RGBA", (W // 2, H // 2)), random.Random(lay.SEED)
    dark, pale = RAMPS["stone"][0], RAMPS["ash"][3]
    run, off, lifted = [at for part in reversed(LINE) for at in part], 0, 0
    for (x0, y0), (x1, y1) in zip(run, run[1:], strict=False):
        for x in range(x0 // 2, x1 // 2):
            off = max(-1, min(1, off + rng.choice((-1, 0, 0, 0, 0, 0, 1))))
            lifted = lifted - 1 if lifted else 2 if rng.random() < 0.03 else 0
            if not lifted:
                y = round((y0 + (y1 - y0) * (2 * x - x0) / (x1 - x0)) / 2) + off
                small.putpixel((x, y), (*dark, 240))
                small.putpixel((x, y + 1), (*dark, 160))
                if rng.random() < 0.7:
                    small.putpixel((x, y + 2), (*pale, 140))
    return kit.up(small)
