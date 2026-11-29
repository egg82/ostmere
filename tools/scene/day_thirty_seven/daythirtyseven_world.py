"""Day thirty-seven's drawn things: the lamps at the lift head on the far hill, where the white column stands up from the
shaft, and night 37's stars over the ridge. Light is drawn, not picked: the kit's lanterns are a single grain at that
distance, and it has no stars.

Story spoilers (content/team/week-six/week-six.md, Art): never shown to the owner."""
from __future__ import annotations

import random

from PIL import Image, ImageDraw, ImageFilter

from day_thirty_six.daythirtysix_poses import COLUMN
from draw import kit
from draw.place import H, W

LAMPS = ((-3, 0), (2, 1), (5, -1))
"""The lamps round the lift head (art half grain, from the column's foot): a few points under the column, clear of the
crest's trees."""
LAMP, HALO = (255, 214, 140), (238, 150, 66)
SKY_FOOT = 62
"""The lowest row (scene pixels) the stars come down to: above the haze over the far crest."""
STARS, BRIGHT = 60, 24
"""How many stars, and how many of them a grain bigger."""
STAR = (240, 244, 255)


def lift_lamps() -> Image.Image:
    """Warm points on the hilltop, each in a faint halo, so the hill reads as a dark shape with lamps at its top."""
    half = Image.new("RGBA", (W // 2, H // 2))
    halo = Image.new("L", half.size)
    d = ImageDraw.Draw(halo)
    x0, y0, _ = COLUMN
    for dx, dy in LAMPS:
        d.ellipse((x0 + dx - 2, y0 + dy - 2, x0 + dx + 2, y0 + dy + 2), fill=90)
    glow = Image.new("RGBA", half.size, (*HALO, 255))
    glow.putalpha(halo.filter(ImageFilter.GaussianBlur(1.2)))
    half.alpha_composite(glow)
    for dx, dy in LAMPS:
        half.putpixel((x0 + dx, y0 + dy), (*LAMP, 255))
    return kit.up(half)


def _sky(backdrop: Image.Image) -> Image.Image:
    """The backdrop's open sky as a mask: in each row above `SKY_FOOT`, the pixels within a shade of the row's usual
    colour (the trees, the ruin and the haze differ from it)."""
    grey = backdrop.convert("L")
    data, w = grey.tobytes(), grey.width
    mask = Image.new("L", grey.size)
    for y in range(SKY_FOOT):
        row = list(data[y * w:(y + 1) * w])
        usual = sorted(row)[len(row) // 2]
        for x, v in enumerate(row):
            if abs(v - usual) <= 2:
                mask.putpixel((x, y), 255)
    return mask


def stars(backdrop: Image.Image) -> Image.Image:
    """Sparse points of light over the open sky, a few of them a grain bigger, none over a tree or the ruin."""
    sky = _sky(backdrop)
    rng = random.Random(37)
    out = Image.new("RGBA", (W, H))
    placed = 0
    for _ in range(STARS * 50):
        x, y = rng.randrange(0, W - 2, 2), rng.randrange(0, SKY_FOOT - 2, 2)
        size = 2 if placed < BRIGHT else 1
        if all(sky.getpixel((x + i, y + j)) for i in range(size + 1) for j in range(size + 1)):
            alpha = rng.randrange(200, 256) if size == 2 else rng.randrange(120, 220)
            ImageDraw.Draw(out).rectangle((x, y, x + size - 1, y + size - 1), fill=(*STAR, alpha))
            placed += 1
            if placed == STARS:
                return out
    raise ValueError(f"only {placed} of {STARS} stars found open sky")
