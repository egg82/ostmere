"""The sown beds in parts: what the frost took of them, and the frost on the ground round them. Today's scene has them only whole.

They are today's nine mounds, three rows of three. The outer end is the right one, away from the camp."""
from __future__ import annotations

import random
from collections.abc import Collection

from PIL import Image, ImageChops, ImageFilter

from day_fifteen import dayfifteen_made as sown
from day_three.daythree_world import FROST
from draw import kit
from draw.place import canvas

type Mound = tuple[int, int]
"""Its row from the back, from 1, and its place in the row from the left, from 0."""
ALL = frozenset((row, i) for row in range(1, sown.ROWS + 1) for i in range(sown.MOUNDS_ROW))
TAKEN: dict[str, frozenset[Mound]] = {
    "row": frozenset({(3, 2)}), "bed": frozenset({(2, 2), (3, 2)}), "two_beds": frozenset(m for m in ALL if m[1] == 2)}
"""By the word that `frost_took` has for it (ruling 540): one, two and three mounds, from the front of the outer end."""
GREEN = 2
NEAR, FAR = 7, 15
"""The widths of the filters that lay the frost round the beds: thick close to them, in patches further out."""


def left(taken: str) -> Image.Image:
    """The green plants that the frost didn't take."""
    return sown.beds(GREEN, ALL - TAKEN[taken])


def killed(taken: str) -> Image.Image:
    return kit.grade(sown.beds(GREEN, TAKEN[taken]), sat=0.1, mul=(1.0, 1.0, 1.0), bright=0.3, contrast=1.0)


def pulled(taken: str) -> Image.Image:
    """The earth they stood in."""
    out = canvas()
    for row in range(1, sown.ROWS + 1):
        out.alpha_composite(sown.turned(row, _in(TAKEN[taken], row)))
    return out


def _in(mounds: Collection[Mound], row: int) -> frozenset[int]:
    return frozenset(i for r, i in mounds if r == row)


def white() -> Image.Image:
    """Frost on the ground at the back and the two sides, none on the plants. It stops at the beds' front edge, so that the
    piece keeps their foot."""
    whole = canvas()
    for row in range(1, sown.ROWS + 1):
        whole.alpha_composite(sown.turned(row))
    whole.alpha_composite(sown.beds(GREEN))
    drawn = kit.point(whole.getchannel("A"), lambda a: 255 if a else 0)
    box = drawn.getbbox()
    assert box is not None
    inside = drawn.filter(ImageFilter.MaxFilter(FAR)).filter(ImageFilter.MinFilter(FAR))
    rng, out = random.Random(GREEN), canvas()
    for width, thick, alpha in ((FAR, 0.45, 110), (NEAR, 0.9, 200)):
        ring = ImageChops.subtract(drawn.filter(ImageFilter.MaxFilter(width)), inside)
        ring.paste(0, (0, box[3], ring.width, ring.height))
        grain = Image.new("L", (ring.width // 2, ring.height // 2))
        for n in range(grain.width * grain.height):
            grain.putpixel((n % grain.width, n // grain.width), alpha if rng.random() < thick else 0)
        frost = Image.new("RGBA", ring.size, (*FROST, 0))
        frost.putalpha(ImageChops.multiply(ring, kit.resize(grain, ring.size)))
        out.alpha_composite(frost)
    return out
