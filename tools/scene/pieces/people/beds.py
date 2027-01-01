"""The poses lying down: flat on the ground, or in a bed with its blanket. Whoever lies there is their own sheet's side view
turned on its back, its head less and its body longer than a standing figure's: the packs' own fallen figures have the same."""
from __future__ import annotations

from collections.abc import Sequence
from functools import cache

from PIL import Image, ImageDraw

from draw import kit
from pieces.people.body import FEET, SIDE, Figure, moved, only_rows, shadow, square
from pieces.ops import mul, recolour, trim, turn
from pieces.palette import INKS, RAMPS

BEDROLL = ("tf_farmandfort/ff_master_tile_sheet.png", (512, 372, 528, 397))
PILLOW = 7
"""How much of the pack's bedroll is its pillow, lying with that end to the left."""
CROWN = (3, 5, 7)
"""The rows of hair left out of a head that lies down."""
LONGER = 6


@cache
def bedroll() -> Image.Image:
    sheet, box = BEDROLL
    return turn(kit.load(sheet).crop(box))


def _rows(img: Image.Image, keep: Sequence[int]) -> Image.Image:
    """These rows of it, in this order, closed up."""
    out = Image.new("RGBA", (img.width, len(keep)))
    for y, row in enumerate(keep):
        out.paste(img.crop((0, row, img.width, row + 1)), (0, y))
    return out


def _tall(img: Image.Image, rows: int) -> Image.Image:
    """That many rows tall: some of its rows drawn twice or left out, none of them near an edge."""
    inner = img.height - 6
    return _rows(img, [0, 1, 2, *(3 + (2 * i + 1) * inner // (2 * (rows - 6)) for i in range(rows - 6)), *range(img.height - 3, img.height)])


def _sized(img: Image.Image, long: int, deep: int) -> Image.Image:
    return turn(_tall(turn(_tall(img, deep)), long)).transpose(Image.Transpose.ROTATE_180)


def _unshadowed(img: Image.Image) -> Image.Image:
    """Without the shadow that the packs draw under everybody's feet: its one colour, as far as it is joined to the lowest row."""
    out, px = img.copy(), img.load()
    box = img.getbbox()
    assert px is not None and box is not None
    at = [(x, box[3] - 1) for x in range(box[0], box[2]) if kit.rgba(px, x, box[3] - 1)[3]]
    dark, seen = kit.rgba(px, *at[0]), set(at)
    while at:
        x, y = at.pop()
        out.putpixel((x, y), (0, 0, 0, 0))
        for near in ((x - 1, y), (x + 1, y), (x, y - 1)):
            if near not in seen and 0 <= near[0] < SIDE and near[1] > FEET[1] - 7 and kit.rgba(px, *near) == dark:
                seen.add(near)
                at.append(near)
    return out


def _down(who: Figure, facing: str) -> tuple[Image.Image, Image.Image]:
    """The head and the body of somebody lying with the head to the left: on their back from the right-hand side view, on
    their side from the left-hand one."""
    img, neck = _unshadowed(only_rows(who.frame(facing), 40, 0)), FEET[1] - (12 if who.child else 16)
    left, top, right, foot = img.getbbox() or (0, 0, SIDE, SIDE)
    head, body = img.crop((left, top, right, neck)), img.crop((left, neck, right, foot))
    return turn(_rows(head, [y for y in range(head.height) if y not in CROWN])), trim(turn(_tall(body, body.height + LONGER - (2 if who.child else 0))))


def lying(who: Figure) -> Image.Image:
    (head, body), out = _down(who, "right"), square()
    long = head.width + body.width
    x = FEET[0] - long // 2
    shadow(out, long - 2)
    out.alpha_composite(body, (x + head.width, FEET[1] - 1 - body.height))
    out.alpha_composite(head, (x, FEET[1] - 1 - head.height))
    return out


def _foot(img: Image.Image, x: int, up: int) -> None:
    """A bandaged foot, left out on top of the blanket."""
    y = FEET[1] - up
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x, y, x + 7, y + 5), 2, fill=INKS["linen3"], outline=INKS["outline"])
    d.line((x + 3, y + 1, x + 3, y + 4), fill=INKS["linen1"])


@cache
def _mat(long: int, deep: int) -> Image.Image:
    """The pack's bedroll with its pillow."""
    return mul(_sized(trim(bedroll()), long, deep), 0.9, 0.9, 0.92)


@cache
def _blanket(long: int, deep: int, cover: str) -> Image.Image:
    """The cloth of the same bedroll in the cover's own colours, its near edge turned back."""
    roll = trim(bedroll())
    out = mul(recolour(_sized(roll.crop((PILLOW, 0, *roll.size)), long, deep), cover), 0.82, 0.82, 0.84)
    edge = ImageDraw.Draw(out)
    edge.line((0, 1, 0, deep - 3), fill=RAMPS[cover][0])
    edge.line((1, 1, 1, deep - 3), fill=RAMPS[cover][3])
    return out


def _bed(who: Figure, facing: str, cover: str, up_to: int | None = None, mat: bool = True) -> Image.Image:
    """The blanket begins `up_to` from the bed's head end, or else at the chin."""
    head, out = _down(who, facing)[0], square()
    long, deep = (23, 16) if who.child else (31, 18)
    x, y, up_to = FEET[0] - long // 2, FEET[1] - deep, up_to or head.width + 2
    if who.foot_out:
        _foot(out, x + long - 3, 12)
    if mat:
        out.alpha_composite(_mat(long, deep), (x, y))
    out.alpha_composite(head, (x + 2, y + (deep - head.height) // 2))
    out.alpha_composite(_blanket(long - up_to, deep, cover), (x + up_to, y))
    return out


def asleep(who: Figure, cover: str, mat: bool = True) -> Image.Image:
    """Without the `mat`: on a bed that is a drawing of its own."""
    return _bed(who, "right", cover, mat=mat)


def on_side(who: Figure, cover: str) -> Image.Image:
    """Asleep on one side, with the face to whoever looks."""
    return _bed(who, "left", cover)


def covered(who: Figure, cover: str) -> Image.Image:
    """The blanket right up over the head: only the top of the hair shows."""
    return _bed(who, "right", cover, 6)


def propped(who: Figure, cover: str) -> Image.Image:
    """Sitting up in a bed, the back against something and the blanket over the legs."""
    out, up = square(), 13 if who.child else 11
    img = only_rows(who.frame("right"), 40, up)
    if who.foot_out:
        _foot(out, FEET[0] + 13, 8)
    out.alpha_composite(_mat(31, 10), (FEET[0] - 15, FEET[1] - 10))
    out.alpha_composite(moved(img, -7, up - 5))
    out.alpha_composite(_blanket(20, 11, cover), (FEET[0] - 4, FEET[1] - 11))
    return out
