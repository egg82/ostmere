"""Operations on a whole walking sheet (three frames across, four facings down), so that one change lands in every frame.
Rows and columns count from a cell's own corner."""
from __future__ import annotations

import colorsys
from collections.abc import Callable

from PIL import Image

from draw import kit
from draw.figures import weathered
from pieces import ops
from pieces.palette import INKS, RAMPS
from pieces.ops import CLEAR, Px, light, remap, shade_of

FACINGS = ("front", "left", "right", "back")
FACE = {"front": (9, 17), "left": (5, 11), "right": (15, 21), "back": (1, 0)}
"""The columns of a cell the face is in."""


def cell(sheet: Image.Image) -> tuple[int, int]:
    return sheet.width // 3, sheet.height // 4


def family(p: Px) -> str:
    """What a pixel of the packs' shared palette is: line, skin, hair and leather (`brown`), a dye, `pale` or `grey`."""
    h, s, v = colorsys.rgb_to_hsv(p[0] / 255, p[1] / 255, p[2] / 255)
    d = h * 360
    if v < 0.31 or (s < 0.5 and (d > 325 or d < 5) and v < 0.5):
        return "line"
    if 250 <= d < 325 and s > 0.15 and v > 0.5:
        return "purple"
    if s < 0.32 and 80 <= d < 325:
        return "pale" if v > 0.7 else "grey"
    if s < 0.1:
        return "pale" if v > 0.7 else "grey"
    dyes = ((16, 0.5, "red"), (20, 0.68, "red"), (44, 0.78, "orange"), (68, 0.42, "yellow"), (176, 0.35, "green"), (255, 0.35, "blue"),
            (335, 0.3, "purple"), (361, 0.6, "red"))
    for top, least, name in dyes:
        if d < top:
            if s > least or (name == "orange" and s > 0.68 and v > 0.9):
                return name
            break
    return "skin" if v > 0.84 else "brown"


def dress(sheet: Image.Image, families: str, ramp: str, top: int = 0, bottom: int = 99, left: int = 0, right: int = 99) -> Image.Image:
    """Recolour these families, in these rows and columns of every cell, to a ramp."""
    (w, h), names = cell(sheet), families.split("+")

    def hit(x: int, y: int, p: Px) -> bool:
        return top <= y % h <= bottom and left <= x % w <= right and family(p) in names
    lights: list[float] = []

    def seen(x: int, y: int, p: Px) -> Px:
        if hit(x, y, p):
            lights.append(light(p))
        return p
    remap(sheet, seen)
    if not lights:
        raise ValueError(f"no {families} pixels to recolour")
    lo, span = min(lights), max(max(lights) - min(lights), 0.3)
    return remap(sheet, lambda x, y, p: (*shade_of(RAMPS[ramp], (light(p) - lo) / span), p[3]) if hit(x, y, p) else p)


def cloth(sheet: Image.Image, ramp: str, top: int, bottom: int, keep: str = "") -> Image.Image:
    """One thick cloth over all that shows in these rows but the dark lines, near even in shade. `keep` "face" leaves a
    block of the face bare in the three facings that have one, "hands" leaves the hands."""
    w, h = cell(sheet)

    def change(x: int, y: int, p: Px) -> Px:
        i, j, f = x % w, y % h, FACINGS[y // h]
        bare = (keep == "face" and FACE[f][0] <= i <= FACE[f][1] and 14 <= j <= 19) or (
            keep == "hands" and 25 <= j <= 27 and (i < 9 or i > 17 or f in ("left", "right")) and family(p) == "skin")
        if not top <= j <= bottom or bare or family(p) == "line":
            return p
        return (*shade_of(RAMPS[ramp], 0.3 + 0.55 * light(p)), p[3])
    return remap(sheet, change)


def facing(sheet: Image.Image, which: str, change: Callable[[Image.Image], Image.Image]) -> Image.Image:
    """One facing's row of the sheet, changed frame by frame."""
    (w, h), y, out = cell(sheet), FACINGS.index(which), sheet.copy()
    for i in range(3):
        out.paste(change(sheet.crop((i * w, y * h, i * w + w, y * h + h))), (i * w, y * h))
    return out


def ink(sheet: Image.Image, which: str, colour: str, *at: str) -> Image.Image:
    """Set down pixels of one ink in every frame of a facing: "x,y" or a block "x,y,w,h"; only over the figure."""
    def change(frame: Image.Image) -> Image.Image:
        for a in at:
            x, y, w, h = (*map(int, a.split(",")), 1, 1)[:4]
            for i, j in ((i, j) for i in range(x, x + w) for j in range(y, y + h)):
                p = frame.getpixel((i, j))
                if isinstance(p, tuple) and p[3]:
                    frame.putpixel((i, j), (*INKS[colour], 255))
        return frame
    return facing(sheet, which, change)


def soften(sheet: Image.Image, k: float) -> Image.Image:
    """Draw every colour this far back to its own grey."""
    def grey(x: int, y: int, p: Px) -> Px:
        g = light(p) * 255
        return (round(g + (p[0] - g) * k), round(g + (p[1] - g) * k), round(g + (p[2] - g) * k), p[3])
    return remap(sheet, grey)


def tall(sheet: Image.Image, n: int, at: int = 26) -> Image.Image:
    """Everybody in it `n` rows taller, by repeating row `at`; shorter when n is less than nothing."""
    w, h = cell(sheet)
    out = Image.new("RGBA", sheet.size, CLEAR)
    for f in range(4):
        for i in range(3):
            c = sheet.crop((i * w, f * h, i * w + w, f * h + h))
            if n > 0:
                out.alpha_composite(c.crop((0, n, w, at)), (i * w, f * h))
                out.alpha_composite(kit.resize(c.crop((0, at - 1, w, at)), (w, n)), (i * w, f * h + at - n))
                out.alpha_composite(c.crop((0, at, w, h)), (i * w, f * h + at))
            else:
                out.alpha_composite(c.crop((0, 0, w, at + n)), (i * w, f * h - n))
                out.alpha_composite(c.crop((0, at, w, h)), (i * w, f * h + at))
    return out


def broad(sheet: Image.Image, n: int, top: int = 20) -> Image.Image:
    """Shoulders and body `n` pixels wider each side, from row `top` down; the head as it was."""
    w, h = cell(sheet)
    out = Image.new("RGBA", sheet.size, CLEAR)
    for f in range(4):
        for i in range(3):
            c = sheet.crop((i * w, f * h, i * w + w, f * h + h))
            body = kit.resize(c.crop((0, top, w, h)), (w + 2 * n, h - top)).crop((n, 0, n + w, h - top))
            out.alpha_composite(body, (i * w, f * h + top))
            out.alpha_composite(c.crop((0, 0, w, top)), (i * w, f * h))
    return out


OPS: dict[str, Callable[..., Image.Image]] = ops.OPS | {f.__name__: f for f in (dress, cloth, ink, soften, weathered, tall, broad)}
