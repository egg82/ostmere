"""The shared operations a recipe's layer runs on what it cut, in order. Each takes an image and plain words or numbers
and gives back a new image, at the packs' own 1x pixels, with hard edges."""
from __future__ import annotations

import colorsys
import random
import sys
from array import array
from collections.abc import Callable, Sequence

from PIL import Image

from draw import kit
from pieces.palette import INKS, RAMPS, Rgb

Px = tuple[int, int, int, int]
CLEAR: Px = (0, 0, 0, 0)
Change = Callable[[int, int, Px], Px]


def remap(img: Image.Image, change: Change) -> Image.Image:
    """Every pixel that is not clear, through `change(x, y, pixel)`."""
    assert img.mode == "RGBA"
    src, wide = img.tobytes(), img.width
    out = bytearray(len(src))
    for i, a in enumerate(src[3::4]):
        if a:
            at = 4 * i
            out[at:at + 4] = bytes(change(i % wide, i // wide, (src[at], src[at + 1], src[at + 2], a)))
    return Image.frombytes("RGBA", img.size, bytes(out))


def remap_colours(img: Image.Image, change: Callable[[Px], Px]) -> Image.Image:
    """As `remap`, for a change that goes by the colour alone: each colour is worked out once."""
    assert img.mode == "RGBA"
    src = array("I", img.tobytes())
    new: dict[int, int] = {}
    for c in set(src):
        r, g, b, a = c.to_bytes(4, sys.byteorder)
        new[c] = int.from_bytes(bytes(change((r, g, b, a))), sys.byteorder) if a else 0
    return Image.frombytes("RGBA", img.size, array("I", map(new.__getitem__, src)).tobytes())


def light(p: Px) -> float:
    return (0.3 * p[0] + 0.59 * p[1] + 0.11 * p[2]) / 255


def of(names: str, p: Px) -> bool:
    """Whether a pixel is one of the kinds in `names` ("blue+green"): by hue, or grey, dark, light, any."""
    h, s, v = colorsys.rgb_to_hsv(p[0] / 255, p[1] / 255, p[2] / 255)
    d, grey = h * 360, s < 0.16
    kinds = {"any": True, "grey": grey, "dark": v < 0.36, "light": v > 0.72,
             "red": not grey and (d < 16 or d >= 335), "brown": not grey and 16 <= d < 48,
             "yellow": not grey and 48 <= d < 68, "green": not grey and 68 <= d < 160,
             "blue": not grey and 160 <= d < 260, "purple": not grey and 260 <= d < 335}
    return any(kinds[n] for n in names.split("+"))


def shade_of(ramp: tuple[Rgb, ...], k: float) -> Rgb:
    at = min(max(k, 0.0), 1.0) * (len(ramp) - 1)
    i = min(int(at), len(ramp) - 2)
    f, a, b = at - i, ramp[i], ramp[i + 1]
    return (round(a[0] + (b[0] - a[0]) * f), round(a[1] + (b[1] - a[1]) * f), round(a[2] + (b[2] - a[2]) * f))


def swap(img: Image.Image, kinds: str, ramp: str) -> Image.Image:
    """Recolour the pixels of these kinds to a ramp, their own darkest to its darkest."""
    assert img.mode == "RGBA"
    src = img.tobytes()
    colours = set(zip(src[::4], src[1::4], src[2::4], src[3::4], strict=True))
    change = {p: light(p) for p in colours if p[3] and of(kinds, p)}
    if not change:
        raise ValueError(f"no {kinds} pixels to recolour")
    lo, span = min(change.values()), max(max(change.values()) - min(change.values()), 0.08)
    new: dict[Px, Px] = {p: (*shade_of(RAMPS[ramp], (k - lo) / span), p[3]) for p, k in change.items()}
    return remap_colours(img, lambda p: new.get(p, p))


def recolour(img: Image.Image, ramp: str) -> Image.Image:
    """All of it to one ramp, which recipes call `ramp`."""
    return swap(img, "any", ramp)


def drop(img: Image.Image, kinds: str) -> Image.Image:
    return remap_colours(img, lambda p: CLEAR if of(kinds, p) else p)


def mul(img: Image.Image, r: float, g: float, b: float) -> Image.Image:
    return remap_colours(img, lambda p: (min(int(p[0] * r), 255), min(int(p[1] * g), 255), min(int(p[2] * b), 255), p[3]))


def fade(img: Image.Image, k: float) -> Image.Image:
    return remap_colours(img, lambda p: (p[0], p[1], p[2], int(p[3] * k)))


def sub(img: Image.Image, x: int, y: int, w: int, h: int) -> Image.Image:
    return img.crop((x, y, x + w, y + h))


def trim(img: Image.Image) -> Image.Image:
    box = img.getchannel("A").getbbox()
    return img.crop(box) if box else img


def clear(img: Image.Image, x: int, y: int, w: int, h: int) -> Image.Image:
    out = img.copy()
    out.paste(CLEAR, (x, y, x + w, y + h))
    return out


def flip(img: Image.Image) -> Image.Image:
    return img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)


def upend(img: Image.Image) -> Image.Image:
    return img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)


def turn(img: Image.Image) -> Image.Image:
    """A quarter turn to the left."""
    return img.transpose(Image.Transpose.ROTATE_90)


def size(img: Image.Image, w: int, h: int) -> Image.Image:
    return kit.resize(img, (w, h))


def halve(img: Image.Image) -> Image.Image:
    """Back to 1x from a sheet drawn at double size."""
    return kit.resize(img, (max(img.width // 2, 1), max(img.height // 2, 1)))


def lean(img: Image.Image, n: int) -> Image.Image:
    """Slide the top row n pixels sideways, the bottom row none."""
    return _slid(img, lambda y: round(n * (img.height - 1 - y) / max(img.height - 1, 1)), abs(n), min(n, 0))


def _slid(img: Image.Image, by: Callable[[int], int], room: int, least: int) -> Image.Image:
    out = Image.new("RGBA", (img.width + room, img.height))
    for y in range(img.height):
        out.paste(img.crop((0, y, img.width, y + 1)), (by(y) - least, y))
    return out


def slope(img: Image.Image, n: int) -> Image.Image:
    """Drop the right-hand column n pixels, the left one none."""
    out = Image.new("RGBA", (img.width, img.height + abs(n)))
    for x in range(img.width):
        y = round(n * x / max(img.width - 1, 1)) - min(n, 0)
        out.paste(img.crop((x, 0, x + 1, img.height)), (x, y))
    return out


def row(img: Image.Image, n: int, dx: int, dy: int = 0) -> Image.Image:
    return each(img, *(f"{i * dx},{i * dy}" for i in range(n)))


def grid(img: Image.Image, across: int, down: int, dx: int, dy: int, stagger: int = 0) -> Image.Image:
    return each(img, *(f"{c * dx + (r % 2) * stagger},{r * dy}" for r in range(down) for c in range(across)))


def corner(at: Sequence[str]) -> tuple[int, int]:
    """The left-most and the top-most of some "x,y" words: where the image `each` makes of them belongs."""
    return min(int(a.split(",")[0]) for a in at), min(int(a.split(",")[1]) for a in at)


def each(img: Image.Image, *at: str) -> Image.Image:
    """The image once at every "x,y", the later over the earlier."""
    spots, (left, top) = [(int(a.split(",")[0]), int(a.split(",")[1])) for a in at], corner(at)
    out = Image.new("RGBA", (max(x for x, _ in spots) - left + img.width, max(y for _, y in spots) - top + img.height))
    for x, y in spots:
        out.alpha_composite(img, (x - left, y - top))
    return out


def speck(img: Image.Image, ink: str, share: float, seed: int = 1) -> Image.Image:
    """Single pixels of an ink over this share of the shape."""
    rng = random.Random(seed)
    return remap(img, lambda x, y, p: (*INKS[ink], p[3]) if rng.random() < share else p)


def dust(img: Image.Image, ink: str, depth: int, seed: int = 1) -> Image.Image:
    """What has settled on it: the top `depth` pixels of every column, ragged by one."""
    rng = random.Random(seed)
    top: dict[int, int] = {}

    def settle(x: int, y: int, p: Px) -> Px:
        first = top.setdefault(x, y - rng.randrange(2))
        return (*INKS[ink], p[3]) if y - first < depth else p
    return remap(img, settle)


def rim(img: Image.Image, ink: str, seed: int = 0) -> Image.Image:
    """Colour the shape's outermost pixels; with a seed, only about two in three of them."""
    a, rng = img.getchannel("A"), random.Random(seed)

    def outer(x: int, y: int) -> bool:
        near = ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
        return any(not (0 <= i < img.width and 0 <= j < img.height and a.getpixel((i, j))) for i, j in near)
    return remap(img, lambda x, y, p: (*INKS[ink], p[3]) if outer(x, y) and (not seed or rng.random() < 0.66) else p)


def dots(img: Image.Image, ink: str, *at: str) -> Image.Image:
    """Single pixels of an ink at every "x,y"."""
    out = img.copy()
    for a in at:
        out.putpixel((int(a.split(",")[0]), int(a.split(",")[1])), (*INKS[ink], 255))
    return out


OPS: dict[str, Callable[..., Image.Image]] = {f.__name__: f for f in (
    swap, drop, mul, fade, sub, trim, clear, flip, upend, turn, size, halve, lean, slope, row, grid, each, speck,
    dust, rim, dots)} | {"ramp": recolour}
