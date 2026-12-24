"""The camp's four small roofs rebuilt steep, each on the posts and the ground it has already, with the ash that slid off it
banked at the foot of its slopes. Today's scene has them only low."""
from __future__ import annotations

import random

from PIL import Image

from day_eight.dayeight_world import ASH_CAP
from day_one import dayone, dayone_pieces
from day_three.daythree_made import BAY, ROOF_BASE, ROOF_SPAN
from draw import kit
from draw.place import put
from pieces.ops import flip

ASH = (*ASH_CAP, (139, 134, 130, 255), (97, 94, 97, 255))
"""From the lit top of a bank down to its foot."""
SIDE = 34
"""How wide the lean-to and the bay are, at 1x."""


def bank(w: int, h: int, seed: int) -> Image.Image:
    """Ash heaped on the ground, at 1x: highest a third of the way along, its top edge ragged by one."""
    img, d = dayone.art(w, h)
    rng, peak = random.Random(seed), w // 3
    for x in range(w):
        fall = (peak - x) / (peak + 1) if x < peak else (x - peak) / (w - peak)
        high = max(1, round(h * (1 - fall ** 2)) - rng.randint(0, 1))
        for y in range(h - high, h):
            deep = y - (h - high)
            d.point((x, y), fill=ASH[3] if y == h - 1 else ASH[min(deep, 2)] if deep < 2 or rng.random() < 0.8 else ASH[1])
    return img


def wood_roof() -> Image.Image:
    """The gable over the drying wall, twice as high."""
    rise, wide = 11, ROOF_SPAN + 4
    img, d = dayone.art(wide, 22 + rise)
    for x in (1, ROOF_SPAN - 1):
        dayone.post(d, x, 10 + rise, 21 + rise)
    img.alpha_composite(dayone.gable(wide, 11 + rise, 31), (0, 1))
    img.alpha_composite(bank(9, 6, 3), (0, 16 + rise))
    img.alpha_composite(flip(bank(9, 5, 4)), (wide - 9, 17 + rise))
    return dayone.placed(img, (ROOF_BASE[0] * 2 - 4, ROOF_BASE[1] * 2 - 2 - 2 * rise))


def _leaning(w: int, h: int, seed: int) -> Image.Image:
    """A lean-to on its own forked post, its roof coming down steeper and so nearer the post."""
    img = Image.new("RGBA", (SIDE, h))
    img.alpha_composite(dayone.shelter(w, h, seed), (SIDE - w, 0))
    return img


def lean_to() -> Image.Image:
    x, y = dayone.LEAN_TO
    out = dayone_pieces.baked("lean_to", dayone.placed(_leaning(26, 36, 11), (x, y - 22)))
    put(out, kit.up(bank(13, 7, 5)), x, y + 34)
    return out


def bay() -> Image.Image:
    out = dayone.placed(_leaning(26, 31, 13), (BAY[0], BAY[1] - 20))
    put(out, kit.up(bank(13, 6, 6)), BAY[0], BAY[1] + 28)
    return out


def shelter() -> Image.Image:
    """The hide's pole frame under a gable of its own."""
    out = dayone_pieces.shelter()
    box = out.getchannel("A").getbbox()
    assert box is not None
    left, top, right, foot = box
    put(out, kit.up(dayone.gable((right - left) // 2, 17, 17)), left, top - 24)
    put(out, kit.up(bank(8, 6, 7)), left, foot - 12)
    put(out, kit.up(flip(bank(8, 5, 8))), right - 16, foot - 10)
    return out
