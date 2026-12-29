"""The poses lying down: flat on the ground, or in a bed with its blanket."""
from __future__ import annotations

from collections.abc import Sequence

from PIL import Image, ImageDraw

from pieces.people.body import FEET, Figure, moved, only_rows, shadow, square
from pieces.ops import trim
from pieces.palette import INKS, RAMPS

ROLL = tuple((*shade, 255) for shade in RAMPS["hide"])


def _roll(long: int, deep: int, shades: Sequence[tuple[int, ...]], fold: int = 0) -> Image.Image:
    """A length of cloth lying flat: lit along its far edge, dark along the near one, with folds across it."""
    img = Image.new("RGBA", (long, deep), shades[2])
    img.paste(shades[3], (1, 1, long - 1, 3))
    img.paste(shades[1], (1, deep - 3, long - 1, deep - 1))
    for x in range(fold, long - 2, fold or long):
        img.paste(shades[1], (x, 3, x + 1, deep - 3))
    img.paste(shades[0], (0, 0, long, 1))
    img.paste(shades[0], (0, deep - 1, long, deep))
    img.paste(shades[0], (0, 0, 1, deep))
    img.paste(shades[0], (long - 1, 0, long, deep))
    for corner in ((0, 0), (long - 1, 0), (0, deep - 1), (long - 1, deep - 1)):
        img.putpixel(corner, (0, 0, 0, 0))
    return img


def _flat(who: Figure, facing: str, shut: bool) -> Image.Image:
    """The figure on its back (or its front) along the ground, the head to the left, without the shadow it stood on."""
    img = only_rows(who.frame(facing), 40, 4)
    if shut and not who.child:
        lid = img.crop((FEET[0], FEET[1] - 19, FEET[0] + 1, FEET[1] - 18))
        for x in (FEET[0] - 2, FEET[0] + 2):
            img.paste(lid, (x, FEET[1] - 19))
    return trim(img.transpose(Image.Transpose.ROTATE_90))


def lying(who: Figure, facing: str = "front", shut: bool = False) -> Image.Image:
    body, out = _flat(who, facing, shut), square()
    shadow(out, body.width)
    out.alpha_composite(body, (FEET[0] - body.width // 2, FEET[1] - body.height))
    return out


def _foot(img: Image.Image, x: int, up: int) -> None:
    """A bandaged foot, left out on top of the blanket."""
    img.paste((*INKS["outline"], 255), (x, FEET[1] - up, x + 8, FEET[1] - up + 6))
    img.paste((*INKS["linen3"], 255), (x + 1, FEET[1] - up + 1, x + 7, FEET[1] - up + 5))
    img.paste((*INKS["linen1"], 255), (x + 3, FEET[1] - up + 1, x + 4, FEET[1] - up + 5))


def _bed(who: Figure, shut: bool, cover: str, up_to: int, mat: bool = True) -> Image.Image:
    body, out = _flat(who, "front", shut), square()
    long, deep = body.width + 5, max(body.height, 14) + 1
    x, y = FEET[0] - long // 2, FEET[1] - deep
    if mat:
        out.alpha_composite(_roll(long, deep, ROLL), (x, y))
    out.alpha_composite(body, (x + 2, y + (deep - body.height) // 2))
    blanket = _roll(long - up_to + 1, deep + 1, [(*s, 255) for s in RAMPS[cover]], 7)
    out.alpha_composite(blanket, (x + up_to, y - 1))
    if who.foot_out:
        _foot(out, x + long - 7, 9)
    return out


def asleep(who: Figure, cover: str, mat: bool = True) -> Image.Image:
    """Without the `mat`: on a bed that is a drawing of its own."""
    return _bed(who, True, cover, 12 if who.child else 15, mat)


def on_side(who: Figure, cover: str) -> Image.Image:
    """Asleep on one side: the head seen in profile, the knees drawn up under the blanket."""
    body, out = _flat(who, "left", True), square()
    long, deep = body.width + 5, 17
    x, y, up_to = FEET[0] - long // 2, FEET[1] - deep, 11 if who.child else 14
    out.alpha_composite(_roll(long, deep, ROLL), (x, y))
    out.alpha_composite(body, (x + 2, y + 2))
    blanket = [(*s, 255) for s in RAMPS[cover]]
    out.alpha_composite(_roll(long - up_to + 1, deep - 4, blanket, 7), (x + up_to, y + 4))
    hip = ImageDraw.Draw(out)
    hip.chord((x + up_to + 1, y + 2, x + up_to + 13, y + 10), 180, 360, fill=blanket[2], outline=blanket[0])
    return out


def covered(who: Figure, cover: str) -> Image.Image:
    """The blanket right up over the head: only the top of the hair shows."""
    return _bed(who, True, cover, 6)


def propped(who: Figure, cover: str) -> Image.Image:
    """Sitting up in a bed, the back against something and the blanket over the legs."""
    out, up = square(), 13 if who.child else 11
    img = only_rows(who.frame("right"), 40, up)
    out.alpha_composite(_roll(34, 10, ROLL), (FEET[0] - 17, FEET[1] - 10))
    out.alpha_composite(moved(img, -9, up - 5))
    out.alpha_composite(_roll(24, 10, [(*s, 255) for s in RAMPS[cover]], 6), (FEET[0] - 7, FEET[1] - 11))
    if who.foot_out:
        _foot(out, FEET[0] + 10, 12)
    return out
