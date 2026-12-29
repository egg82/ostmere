"""The camp's three low shelters: a roof laid on forked posts, open to the front and to one side, its other end closed with
leaning poles. The lean-to and the bay are open to the right, the shelter is the same build mirrored. Each is two drawings at
one place: the back, which lies under whoever sleeps in it, and the front, the roof and the posts, which stands over them.
Rebuilt steep, each has the ash that slid off it banked at its closed end. Cut from Farm and Fort's straw roof, canvas, log
wall and hay."""
from __future__ import annotations

from collections.abc import Callable
from typing import NamedTuple

from PIL import Image, ImageDraw

from day_one import dayone
from day_one.dayone import NAVY, WOOD_HI, WOOD_LINE
from day_three.daythree_made import BAY, FF_SHEET, HAY
from day_two.daytwo import SHELTER, bedroll
from draw import kit
from draw.place import canvas, put
from draw.tints import WOOD
from pieces.forms.roofs import bank
from pieces.ops import flip, mul, recolour, slope, sub

WIDE = 34
"""How wide each is, at 1x."""
STRAW, LOGS, CANVAS = (165, 337, 199, 394), (368, 38, 412, 100), (353, 576, 398, 608)
"""The straw roof with its ragged eave, the wall of logs and the stretched canvas, on Farm and Fort's sheet."""


class Pitch(NamedTuple):
    high: int
    """The whole of it, at 1x."""
    drop: int
    """How much lower the roof hangs at its closed end."""
    thin: int
    """How much less of the roof is seen from the front."""


PITCHES = {"low": Pitch(35, 7, 0), "steep": Pitch(40, 14, 1)}


def _cut(box: tuple[int, int, int, int]) -> Image.Image:
    return kit.load(FF_SHEET).crop(box)


def _edged(roof: Image.Image) -> Image.Image:
    """The pack's dark line down both ends of a roof."""
    d = ImageDraw.Draw(roof)
    for x, ink in ((0, NAVY), (WIDE - 1, NAVY), (1, WOOD_LINE), (WIDE - 2, WOOD_LINE)):
        d.line((x, 1, x, roof.height - 2), fill=ink)
    roof.putpixel((0, 0), (0, 0, 0, 0))
    roof.putpixel((WIDE - 1, 0), (0, 0, 0, 0))
    return roof


def straw(deep: int) -> Image.Image:
    """The roof's lit top and, under it, as much of its ragged lower courses as `deep` leaves room for, weathered, with
    sticks laid down it against the wind."""
    whole, eave = _cut(STRAW), 9
    out = Image.new("RGBA", (WIDE, deep))
    out.paste(sub(whole, 0, 0, WIDE, deep - eave), (0, 0))
    out.paste(sub(whole, 0, whole.height - eave, WIDE, eave), (0, deep - eave))
    out = mul(out, 0.86, 0.78, 0.78)
    d = ImageDraw.Draw(out)
    for x, long in ((7, deep - 3), (17, deep - 2), (26, deep - 4)):
        d.line((x + 1, 1, x + 1, long), fill=WOOD_LINE)
        d.line((x, 0, x, long), fill=WOOD_HI)
    return _edged(out)


def poles(deep: int) -> Image.Image:
    """Logs laid side by side down the slope their ends uneven."""
    out, logs = Image.new("RGBA", (WIDE, deep)), _cut(LOGS)
    for n, x in enumerate(range(0, WIDE, 5)):
        short = (1, 0, 2, 0, 1, 2, 0)[n]
        out.alpha_composite(sub(logs, 13 + 5 * (n % 4), 8, min(5, WIDE - x), deep - short), (x, 0))
        ImageDraw.Draw(out).line((x, deep - short - 1, x + 4, deep - short - 1), fill=NAVY)
    d = ImageDraw.Draw(out)
    d.line((0, 0, WIDE, 0), fill=NAVY)
    return _edged(out)


def _skin(wide: int, long: int, brown: float) -> Image.Image:
    """One hide hung over a pole at each side: lit along its top, darker toward its hem, the hem's corners drawn up."""
    out = mul(sub(recolour(_cut(CANVAS), "hide"), 12, 14, wide, long), brown, brown * 0.95, brown * 0.92)
    for y, k in ((1, 1.12), (long - 3, 0.8), (long - 2, 0.6)):
        out.paste(mul(sub(out, 0, y, wide, 1), k, k, k), (0, y))
    d = ImageDraw.Draw(out)
    d.line((0, 0, wide, 0), fill=NAVY)
    d.line([(0, long - 3), (1, long - 2), (2, long - 1), (wide - 3, long - 1), (wide - 2, long - 2), (wide - 1, long - 3)], fill=NAVY)
    d.point([(0, long - 1), (0, long - 2), (1, long - 1), (wide - 1, long - 1), (wide - 1, long - 2), (wide - 2, long - 1)], fill=(0, 0, 0, 0))
    return out


def hide(deep: int) -> Image.Image:
    """Four hides side by side over the poles, no two next to each other of one brown."""
    out = Image.new("RGBA", (WIDE, deep))
    for x, wide, brown in ((0, 9, 0.8), (9, 9, 0.66), (18, 8, 0.86), (26, 8, 0.72)):
        out.paste(_skin(wide, deep, brown), (x, 0))
    d = ImageDraw.Draw(out)
    for x in (8, 17, 25):
        d.line((x, 0, x, deep - 3), fill=WOOD_HI)
        d.line((x + 1, 1, x + 1, deep - 3), fill=WOOD_LINE)
    return _edged(out)


def back(high: int, drop: int, deep: int) -> Image.Image:
    """The dark under the roof, the poles of the back wall in it, and the dry grass on the ground."""
    out = Image.new("RGBA", (WIDE, high))
    d, dark, top = ImageDraw.Draw(out), Image.new("L", out.size), deep
    ImageDraw.Draw(dark).polygon([(1, top + drop), (WIDE - 3, top), (WIDE - 3, high - 2), (1, high - 2)], fill=255)
    wall = mul(sub(_cut(LOGS), 13, 8, 24, high - deep - 5), 0.4, 0.42, 0.52)
    out.alpha_composite(wall, (3, top + 2))
    out.alpha_composite(sub(wall, 5, 0, 5, wall.height), (26, top + 2))
    out = Image.composite(Image.alpha_composite(Image.new("RGBA", out.size, NAVY), out), Image.new("RGBA", out.size), dark)
    d = ImageDraw.Draw(out)
    hay = mul(_cut(HAY), 0.72, 0.66, 0.66)
    out.alpha_composite(sub(hay, 0, 6, 24, 7), (3, high - 8))
    out.alpha_composite(sub(hay, 6, 6, 12, 7), (19, high - 8))
    d.line((0, high - 1, WIDE - 1, high - 1), fill=dayone.GROUND_SHADOW)
    return out


def front(high: int, drop: int, roof: Image.Image) -> Image.Image:
    """The roof, higher at the right, on its forked post there and on a pair of poles that close the left end."""
    out = Image.new("RGBA", (WIDE, high))
    d = ImageDraw.Draw(out)
    dayone.post(d, 0, drop + 4, high - 1)
    dayone.post(d, 3, drop + 4, high - 2)
    dayone.post(d, WIDE - 5, 4, high - 1)
    out.alpha_composite(flip(slope(flip(roof), drop)), (0, 2))
    d.line((WIDE - 5, 0, WIDE - 5, 3), fill=NAVY)
    d.line((WIDE - 4, 0, WIDE - 4, 3), fill=WOOD_HI)
    d.line((WIDE - 3, 1, WIDE - 3, 3), fill=NAVY)
    return out


def _built(part: str, pitch: str, roof: Callable[[int], Image.Image], deep: int) -> Image.Image:
    high, drop, thin = PITCHES[pitch]
    if part == "back":
        return back(high, drop, deep - thin)
    out = front(high, drop, roof(deep - thin))
    if pitch == "steep":
        out.alpha_composite(bank(9, 6, 5), (0, high - 6))
    return out


def _placed(img: Image.Image, at: tuple[float, float], low: int) -> Image.Image:
    """`at` is the top-left of a drawing `low` high that stands on the same ground."""
    out = canvas()
    put(out, kit.up(kit.grade(img, **WOOD)), at[0], at[1] + 2 * (low - img.height))
    return out


def lean_to(part: str, pitch: str) -> Image.Image:
    return _placed(_built(part, pitch, straw, 12), dayone.LEAN_TO, 25)


def bay(part: str, pitch: str) -> Image.Image:
    return _placed(_built(part, pitch, poles, 10), BAY, 21)


def shelter(part: str, pitch: str) -> Image.Image:
    """Open to the left, a bedroll on the grass in it."""
    out = flip(_built(part, pitch, hide, 12))
    if part == "back":
        roll = bedroll()
        roll = mul(kit.resize(roll, (roll.width // 2, roll.height // 2)), 0.78, 0.76, 0.78)
        for y, rows in ((14, sub(roll, 0, 0, roll.width, 5)), (9, sub(roll, 0, roll.height - 6, roll.width, 6))):   # flatter than the pack's
            out.alpha_composite(rows, (5, out.height - y))
    return _placed(out, SHELTER, 24)
