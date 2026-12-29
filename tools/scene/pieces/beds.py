"""The beds by the stream: low rows of turned earth, what stands in them, what the frost took, and the frost on the ground
round them. The outer end is the right one, away from the camp."""
from __future__ import annotations

import random
from collections.abc import Collection

from PIL import Image, ImageChops, ImageFilter

from day_fifteen.dayfifteen_made import SOWN, WHEAT
from day_four.dayfour_made import TURNED
from day_three.daythree_world import FROST
from draw import kit
from draw.place import canvas
from pieces.ops import CLEAR, light, mul, recolour, remap

type Plot = tuple[int, int]
"""Its row from the back, from 1, and its third of the row from the left, from 0."""
ROWS, THIRDS = 3, 3
ALL = frozenset((row, i) for row in range(1, ROWS + 1) for i in range(THIRDS))
TAKEN: dict[str, frozenset[Plot]] = {
    "row": frozenset({(3, 2)}), "bed": frozenset({(2, 2), (3, 2)}), "two_beds": frozenset(p for p in ALL if p[1] == 2)}
"""By the word that `frost_took` has for it (ruling 540): one, two and three plots, from the front of the outer end."""
FIELD, FURROWS = "tf_farmandfort/ff_master_tile_sheet.png", (380, 388, 397)
"""The pack's ploughed field, and where three of its furrows begin."""
WIDE, DEEP = 12, 7
"""A plot at the packs' 1x."""
SHOOT, GROWN, OUTLINE = 4, 6, 0.36
"""How much of the wheat stands out of the earth, first and later. The shoots are too small for the wheat's own outline, which is darker than this."""
NEAR, FAR = 7, 15
"""The widths of the filters that lay the frost round the beds: thick close to them, in patches further out."""


def _furrow(row: int) -> Image.Image:
    """The pack's furrow in dark earth, its edges and its two ends crumbled."""
    top, rng = FURROWS[row - 1], random.Random(row)
    out = mul(recolour(kit.load(FIELD).crop((36, top, 36 + WIDE * THIRDS, top + DEEP)), "earth"), 0.88, 0.86, 0.88)
    for x in range(out.width):
        gone = max(0, 3 - min(x, out.width - 1 - x)) + rng.choice((0, 0, 1))
        out.paste((0, 0, 0, 0), (x, 0, x + 1, gone))
        out.paste((0, 0, 0, 0), (x, DEEP - max(gone - 1, rng.choice((0, 1))), x + 1, DEEP))
    return out


def _put(out: Image.Image, img: Image.Image, x: int, y: int) -> None:
    out.alpha_composite(kit.up(img), (TURNED[0] + x * 2, TURNED[1] - 2 + y * 2))


def _earth(plots: Collection[Plot]) -> Image.Image:
    out = canvas()
    for row, i in sorted(plots):
        _put(out, _furrow(row).crop((i * WIDE, 0, (i + 1) * WIDE, DEEP)), i * WIDE, (row - 1) * DEEP)
    return out


def _plants(plots: Collection[Plot], tall: int, ramp: str) -> Image.Image:
    """Two to a plot, on the crest: the first `tall` pixels of the pack's young wheat out of the earth."""
    left, top, right, _ = SOWN[0]
    out, plant = canvas(), kit.load(WHEAT).crop((left, top, right, top + tall))
    if tall == SHOOT:
        plant = remap(plant, lambda x, y, p: p if light(p) > OUTLINE else CLEAR)
    plant = recolour(plant, ramp)
    for row, i in sorted(plots):
        rng = random.Random(row * 10 + i)
        for x in (1, 7):
            _put(out, plant, i * WIDE + x + rng.randrange(2), (row - 1) * DEEP + 4 + rng.randrange(2) - tall)
    return out


def turned(rows: int) -> Image.Image:
    return _earth([p for p in ALL if p[0] <= rows])


def sown() -> Image.Image:
    """The first shoots."""
    return _plants(ALL, SHOOT, "green")


def green() -> Image.Image:
    return _plants(ALL, GROWN, "green")


def left(taken: str) -> Image.Image:
    """The green plants that the frost didn't take."""
    return _plants(ALL - TAKEN[taken], GROWN, "green")


def killed(taken: str) -> Image.Image:
    return _plants(TAKEN[taken], GROWN, "char")


def pulled(taken: str) -> Image.Image:
    """The earth they stood in."""
    return _earth(TAKEN[taken])


def white() -> Image.Image:
    """Frost on the ground at the back and the two sides, none on the plants. It stops at the beds' front edge, so that the
    piece keeps their foot."""
    whole = turned(ROWS)
    whole.alpha_composite(green())
    drawn = kit.point(whole.getchannel("A"), lambda a: 255 if a else 0)
    box = drawn.getbbox()
    assert box is not None
    inside = drawn.filter(ImageFilter.MaxFilter(FAR)).filter(ImageFilter.MinFilter(FAR))
    rng, out = random.Random(2), canvas()
    for width, thick, alpha in ((FAR, 0.3, 90), (NEAR, 0.6, 150)):
        ring = ImageChops.subtract(drawn.filter(ImageFilter.MaxFilter(width)), inside)
        ring.paste(0, (0, box[3], ring.width, ring.height))
        grain = Image.new("L", (ring.width // 2, ring.height // 2))
        for n in range(grain.width * grain.height):
            grain.putpixel((n % grain.width, n // grain.width), alpha if rng.random() < thick else 0)
        frost = Image.new("RGBA", ring.size, (*FROST, 0))
        frost.putalpha(ImageChops.multiply(ring, kit.resize(grain, ring.size)))
        out.alpha_composite(frost)
    return out
