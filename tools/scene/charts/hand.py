"""A burnt stick on hide. Strokes are laid as pressure, and the hide's tooth takes what the pressure doesn't reach, so a line is
uneven, breaks where the hand is light, and shows the same grain as whatever is drawn beside it.

Everything is in the sheet's own pixels. One seed gives one drawing: no clock, no unseeded noise.
"""
from __future__ import annotations

import math
import random
from collections.abc import Sequence

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from draw import kit

type Spot = tuple[float, float]
type Path = Sequence[Spot]
type Colour = tuple[int, int, int]

OVER = 2
"""Drawn this many times too large and brought down."""
CHARCOAL: Colour = (45, 38, 33)
INK: Colour = (38, 30, 34)
"""Runs into the hide, so little of the tooth shows in it."""
FADED: Colour = (72, 54, 46)
"""Ink that has been on its sheet for years."""


class Drift:
    """A slow wander between -1 and 1: what a hand does along a line."""

    def __init__(self, rng: random.Random, wave: float) -> None:
        self.parts = [(wave * k, rng.uniform(0, math.tau), share) for k, share in ((1.0, .5), (.43, .3), (.19, .2))]

    def __call__(self, along: float) -> float:
        return sum(share * math.sin(math.tau * along / wave + phase) for wave, phase, share in self.parts)


def walk(path: Path, step: float = 1.0) -> list[Spot]:
    """The same line in even steps."""
    out, left = [path[0]], step
    for (ax, ay), (bx, by) in zip(path, path[1:], strict=False):
        long = math.hypot(bx - ax, by - ay)
        while long and left <= long:
            out.append((ax + (bx - ax) * left / long, ay + (by - ay) * left / long))
            left += step
        left -= long
    return [*out, path[-1]]


def curve(path: Path) -> list[Spot]:
    """A round line through the points (Catmull-Rom)."""
    if len(path) < 3:
        return walk(path)
    ends = [path[0], *path, path[-1]]
    out: list[Spot] = []
    for a, b, c, d in zip(ends, ends[1:], ends[2:], ends[3:], strict=False):
        for t in (n / 16 for n in range(16)):
            out.append((_between(a[0], b[0], c[0], d[0], t), _between(a[1], b[1], c[1], d[1], t)))
    return walk([*out, path[-1]])


def _between(a: float, b: float, c: float, d: float, t: float) -> float:
    return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)


def beside(path: Path, off: float) -> list[Spot]:
    """The line that runs this far to the right of another as it is walked."""
    out: list[Spot] = []
    for i, (x, y) in enumerate(path):
        (ax, ay), (bx, by) = path[max(0, i - 4)], path[min(len(path) - 1, i + 4)]
        long = math.hypot(bx - ax, by - ay) or 1
        out.append((x - (by - ay) / long * off, y + (bx - ax) / long * off))
    return out


def ring(x: float, y: float, wide: float, high: float, start: float = 0, turn: float = 1.04) -> list[Spot]:
    """An oval as it is drawn by hand: from `start` (in turns), and a little past where it began."""
    steps = max(24, int((wide + high) * 2))
    return [(x + wide * math.cos(math.tau * (start + turn * n / steps)), y + high * math.sin(math.tau * (start + turn * n / steps)))
            for n in range(steps + 1)]


def tooth(size: tuple[int, int], seed: str) -> Image.Image:
    """The grain of a whole sheet, at the size strokes are laid in: mid grey, dark where the hide takes charcoal first."""
    rng, (w, h) = random.Random(f"{seed}/tooth"), (size[0] * OVER, size[1] * OVER)
    fine = Image.frombytes("L", (w, h), rng.randbytes(w * h)).filter(ImageFilter.GaussianBlur(1.1))
    rough = kit.resize(Image.frombytes("L", (w // 5, h // 3), rng.randbytes((w // 5) * (h // 3))), (w, h), Image.Resampling.BICUBIC)
    return Image.blend(kit.point(fine, lambda v: max(0, min(255, round(128 + (v - 128) * 3.4)))), rough, .3)


class Hand:
    """What is drawn of one thing, on the whole sheet's canvas."""

    def __init__(self, grain: Image.Image, seed: str) -> None:
        self.grain, self.rng = grain, random.Random(seed)
        self.inks: dict[Colour, Image.Image] = {}
        self.glows: list[tuple[Colour, Image.Image]] = []
        self.rubbed: Image.Image | None = None
        self.on: Image.Image | None = None
        """The hide it is drawn on, where that isn't the sheet's own."""
        self.laid: Image.Image | None = None
        """Another hide, put over the first."""
        self.trimmed = False
        """Cut at the hide's edge: for a road that runs off it."""

    def _blank(self) -> Image.Image:
        return Image.new("L", self.grain.size, 0)

    def stroke(self, path: Path, wide: float = 5, press: float = .85, *, colour: Colour = CHARCOAL, wobble: float = 1.0,
               taper: float = .45, lifts: float = 0) -> None:
        """One pull of the stick. `taper`: how thin the ends are, 1 for blunt. `lifts`: how many times in 100 px it leaves the hide."""
        steps, rng = walk(path), self.rng
        sway, swell, lean = Drift(rng, 70), Drift(rng, 38), Drift(rng, 52)
        long = len(steps)
        gaps = [(rng.uniform(.08, .92) * long, rng.uniform(1.5, 4)) for _ in range(int(lifts * long / 100 + rng.random()))]
        swayed = beside(steps, 1) if long > 2 else steps
        ink = self.inks.setdefault(colour, self._blank())
        left, top, right, low = self._around(steps, wide + 4)
        if right <= left or low <= top:
            return
        laid = Image.new("L", (right - left, low - top), 0)
        pen, ends = ImageDraw.Draw(laid), min(14.0, long / 2.5) or 1
        for i, ((x, y), (nx, ny)) in enumerate(zip(steps, swayed, strict=True)):
            if any(abs(i - at) < half for at, half in gaps):
                continue
            off = wobble * 1.5 * sway(i)
            thin = taper + (1 - taper) * min(1.0, min(i + 1, long - i) / ends)
            half = max(.5, wide / 2 * (1 + .28 * swell(i)) * thin) * OVER
            px, py = (x + (nx - x) * off) * OVER - left, (y + (ny - y) * off) * OVER - top
            pen.ellipse((px - half, py - half, px + half, py + half), fill=round(255 * max(0, min(1, press * (.84 + .22 * lean(i))))))
        ink.paste(ImageChops.lighter(ink.crop((left, top, right, low)), laid), (left, top))

    def _around(self, path: Path, room: float) -> tuple[int, int, int, int]:
        xs, ys, (w, h) = [x for x, _ in path], [y for _, y in path], self.grain.size
        return (max(0, int((min(xs) - room) * OVER)), max(0, int((min(ys) - room) * OVER)),
                min(w, int((max(xs) + room) * OVER)), min(h, int((max(ys) + room) * OVER)))

    def fill(self, shape: Path, press: float = .5, *, colour: Colour = CHARCOAL) -> None:
        """Rubbed in with the side of the stick."""
        ink = self.inks.setdefault(colour, self._blank())
        laid = self._blank()
        ImageDraw.Draw(laid).polygon([(x * OVER, y * OVER) for x, y in shape], fill=round(255 * press))
        self.inks[colour] = ImageChops.lighter(ink, laid)

    def glow(self, path: Path, wide: float, strength: float, colour: Colour, soft: float) -> None:
        """Light, which has no grain."""
        laid = self._blank()
        ImageDraw.Draw(laid).line([(x * OVER, y * OVER) for x, y in path], fill=round(255 * strength), width=round(wide * OVER), joint="curve")
        self.glows.append((colour, laid.filter(ImageFilter.GaussianBlur(soft * OVER))))

    def rub(self, x: float, y: float, wide: float, high: float) -> None:
        """Rubs out what is under it with a thumb first, so that a mark put in later can be read."""
        laid = self.rubbed or self._blank()
        ImageDraw.Draw(laid).ellipse(((x - wide) * OVER, (y - high) * OVER, (x + wide) * OVER, (y + high) * OVER), fill=225)
        self.rubbed = laid

    def lay(self, other: Image.Image) -> None:
        """With its shadow along its edge."""
        near = kit.point(other.getchannel("A").filter(ImageFilter.GaussianBlur(4)), lambda v: v * 55 // 100)
        self.laid = Image.new("RGBA", other.size, (0, 0, 0, 0))
        self.laid.paste(_tinted(CHARCOAL, near), (1, 4))
        self.laid.alpha_composite(other)

    def drawn(self, hide: Image.Image) -> Image.Image:
        """All of it, on nothing: the hide shows only where it was rubbed clean."""
        size = hide.size
        out = Image.new("RGBA", size, (0, 0, 0, 0))
        if self.laid:
            out.alpha_composite(self.laid)
        if self.rubbed:
            clean = (self.on or hide).convert("RGB").convert("RGBA")
            clean.putalpha(kit.resize(self.rubbed.filter(ImageFilter.GaussianBlur(5 * OVER)), size, Image.Resampling.BOX))
            out.alpha_composite(clean)
        for colour, light in self.glows:
            out.alpha_composite(_tinted(colour, kit.resize(light, size, Image.Resampling.BOX)))
        for colour, ink in self.inks.items():
            smudge = kit.point(ink.filter(ImageFilter.GaussianBlur(3.5 * OVER)), lambda v: v * 30 // 100)
            bare = 26 if colour in (INK, FADED) else 72   # of 100: how much of the tooth it leaves
            bite = ImageChops.subtract(ink.filter(ImageFilter.GaussianBlur(.55 * OVER)), _less(self.grain, bare))
            took = ImageChops.lighter(kit.point(bite, lambda v: min(232, v * 24 // 10)), smudge)
            out.alpha_composite(_tinted(colour, kit.resize(took, size, Image.Resampling.BOX)))
        if self.trimmed:
            out.putalpha(ImageChops.multiply(out.getchannel("A"), hide.getchannel("A")))
        return out


def _less(grey: Image.Image, share: int) -> Image.Image:
    return kit.point(grey, lambda v: v * share // 100)


def _tinted(colour: Colour, alpha: Image.Image) -> Image.Image:
    img = Image.new("RGBA", alpha.size, (*colour, 0))
    img.putalpha(alpha)
    return img
