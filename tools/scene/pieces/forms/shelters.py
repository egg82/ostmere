"""The camp's two low shelters, the lean-to and the bay: a roof laid on two forked posts, open to the front and to the right,
its left end closed with leaning poles. Each is two drawings at one place: the back, which lies under whoever sleeps in it,
and the front, the roof and the posts, which stands over them. Cut from Farm and Fort's straw roof, log wall, posts and hay."""
from __future__ import annotations

from collections.abc import Callable

from PIL import Image, ImageDraw

from day_one import dayone
from day_one.dayone import NAVY, WOOD_HI, WOOD_LINE
from day_three.daythree_made import BAY, FF_SHEET, HAY
from draw import kit
from draw.place import canvas, put
from draw.tints import WOOD
from pieces.ops import flip, mul, slope, sub

WIDE = 34
"""How wide both are, at 1x."""
DROP = 7
"""How much lower the roof hangs at its left end."""
STRAW, LOGS = (165, 337, 199, 394), (368, 38, 412, 100)
"""The straw roof with its ragged eave, and the wall of logs, on Farm and Fort's sheet."""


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


def back(high: int, deep: int) -> Image.Image:
    """The dark under the roof, the poles of the back wall in it, and the dry grass on the ground."""
    out = Image.new("RGBA", (WIDE, high))
    d = ImageDraw.Draw(out)
    top = deep
    d.polygon([(1, top + DROP), (WIDE - 3, top), (WIDE - 3, high - 2), (1, high - 2)], fill=NAVY)
    wall = mul(sub(_cut(LOGS), 13, 8, 24, high - deep - 5), 0.4, 0.42, 0.52)
    out.alpha_composite(wall, (3, top + 2))
    out.alpha_composite(sub(wall, 5, 0, 5, wall.height), (26, top + 2))
    hay = mul(_cut(HAY), 0.72, 0.66, 0.66)
    out.alpha_composite(sub(hay, 0, 6, 24, 7), (3, high - 8))
    out.alpha_composite(sub(hay, 6, 6, 12, 7), (19, high - 8))
    d.line((0, high - 1, WIDE - 1, high - 1), fill=dayone.GROUND_SHADOW)
    return out


def front(high: int, roof: Image.Image) -> Image.Image:
    """The roof, higher at the right, on its forked post there and on a pair of poles that close the left end."""
    out = Image.new("RGBA", (WIDE, high))
    d = ImageDraw.Draw(out)
    dayone.post(d, 0, DROP + 4, high - 1)
    dayone.post(d, 3, DROP + 4, high - 2)
    dayone.post(d, WIDE - 5, 4, high - 1)
    out.alpha_composite(flip(slope(flip(roof), DROP)), (0, 2))
    d.line((WIDE - 5, 0, WIDE - 5, 3), fill=NAVY)
    d.line((WIDE - 4, 0, WIDE - 4, 3), fill=WOOD_HI)
    d.line((WIDE - 3, 1, WIDE - 3, 3), fill=NAVY)
    return out


def _placed(img: Image.Image, at: tuple[float, float], high: int) -> Image.Image:
    """Standing where the low one always has: `at` is its top-left, `high` its height there."""
    out = canvas()
    put(out, kit.up(kit.grade(img, **WOOD)), at[0], at[1] + 2 * (high - img.height))
    return out


def _both(part: str, high: int, roof: Callable[[int], Image.Image], deep: int) -> Image.Image:
    return back(high, deep) if part == "back" else front(high, roof(deep))


def lean_to(part: str) -> Image.Image:
    return _placed(_both(part, 35, straw, 12), dayone.LEAN_TO, 25)


def bay(part: str) -> Image.Image:
    return _placed(_both(part, 35, poles, 10), BAY, 21)
