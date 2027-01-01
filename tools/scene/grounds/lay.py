"""How a ground is laid from its recipe: which part of it is what (`shape`, `kinds`), and the pixels (`lay`).

The shapes need no art, so the check on where people stand reads the same edges that are drawn."""
from __future__ import annotations

import random
import tomllib
from collections.abc import Sequence
from functools import cache
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from draw import kit, parts, rim, valley
from draw.place import LIP, canvas
from grounds import rims

HERE = Path(__file__).resolve().parent
T = kit.T
SEED = 1101
AIR = (480, 288)
SPECKS = 420
"""How many specks of ash the air's own tile has: as many as today's first frame."""
SPECK = (196, 188, 176)
STEP = 24
"""How much lighter a pixel is for the next colour of a `ramp`."""

Shape = dict[str, Any]
Recipe = dict[str, Any]
Size = tuple[int, int]


@cache
def materials() -> dict[str, Any]:
    return tomllib.loads((HERE / "materials.toml").read_text())


def _ragged(mask: Image.Image, rng: random.Random) -> Image.Image:
    """The mask with every row and column slid by a slow random walk of up to two of its pixels."""
    def walk(n: int) -> list[int]:
        at = 0
        out: list[int] = []
        for _ in range(n):
            at = max(-2, min(2, at + rng.choice((-1, 0, 0, 0, 1))))
            out.append(at)
        return out
    w, h = mask.size
    rows = Image.new("L", mask.size)
    for y, d in enumerate(walk(h)):
        rows.paste(mask.crop((0, y, w, y + 1)), (d, y))
    out = Image.new("L", mask.size)
    for x, d in enumerate(walk(w)):
        out.paste(rows.crop((x, 0, x + 1, h)), (x, d))
    return out


def _scattered(mask: Image.Image, reach: int, seed: int) -> Image.Image:
    """The mask with its edge gone out in single pixels, thinner the farther out, over about `reach` to each side."""
    soft = mask.filter(ImageFilter.GaussianBlur(reach / 2))
    grain = random.Random(seed).randbytes(mask.width * mask.height)
    noise = kit.point(Image.frombytes("L", mask.size, grain), lambda v: min(v, 254))        # so the middle stays whole
    return kit.point(ImageChops.subtract(soft, noise), lambda v: 255 if v else 0)


def shape(size: Size, s: Shape, seed: int) -> Image.Image:
    """Where a shape is: `box`, an `oval` in a box, a `line` with its `wide`, or an area by its corners (`area`). Natural edges
    are ragged; `built` ones are straight. Its `arms` are more shapes in the same outline, with no
    edge between: a fork. Worked at the packs' 1x, and then `scatter`, how far an edge goes out in single
    pixels, at the scene's own."""
    small = Image.new("L", (size[0] // 2, size[1] // 2))
    d = ImageDraw.Draw(small)
    if "box" in s:
        x0, y0, x1, y1 = (v // 2 for v in s["box"])
        d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=255)
    elif "oval" in s:
        d.ellipse([v // 2 for v in s["oval"]], fill=255)
    elif "line" in s:
        at, wide = [(x // 2, y // 2) for x, y in s["line"]], s["wide"] // 2
        d.line(at, fill=255, width=wide)
        for x, y in at:
            d.ellipse((x - wide // 2, y - wide // 2, x + wide // 2, y + wide // 2), fill=255)
    else:
        d.polygon([(x // 2, y // 2) for x, y in s["area"]], fill=255)
    mask = kit.resize(small if s.get("built") else _ragged(small, random.Random(seed)), size)
    for n, arm in enumerate(s.get("arms", []), 1):
        mask = ImageChops.lighter(mask, shape(size, arm, seed + 100 * n))
    return _scattered(mask, s["scatter"], seed) if "scatter" in s else mask


def kinds(size: Size, recipe: Recipe) -> Image.Image:
    """The ground as the check sees it: 255 where nobody can stand, 0 elsewhere. A later shape covers an earlier one."""
    table = materials()
    out = Image.new("L", size)
    for i, s in enumerate(recipe.get("shapes", [])):
        out.paste(255 if table[s["of"]]["kind"] in ("water", "wall") else 0, (0, 0), shape(size, s, SEED + i))
    return out


def fill(size: Size, name: str, seed: int, box: Sequence[int] | None = None) -> Image.Image:
    """A picture's worth of one material. A `box` material starts at the shape's own corner and is as high as it is."""
    m, rng = materials()[name], random.Random(seed)
    sheet, img, k = kit.load(m["sheet"]), Image.new("RGBA", size), m.get("scale", 1)
    if "box" in m:
        x, y, w, h = m["box"]
        block = kit.resize(sheet.crop((x, y, x + w, y + h)), (w * k, h * k))
        w, h = block.size
        left, top = (box[0], box[1]) if box else (0, 0)
        if box and (high := box[3] - box[1]) < h:
            half = high // 2
            foot = block.crop((0, h - high + half, w, h))
            block = block.crop((0, 0, w, high))
            block.paste(foot, (0, half))
        for ty in range(top, size[1], block.height):
            for tx in range(left, size[0], w):
                img.paste(block, (tx, ty))
    else:
        side = T // k
        tiles = [kit.resize(sheet.crop((c * side, r * side, (c + 1) * side, (r + 1) * side)), (T, T)) for c, r in m["cells"]]
        for ty in range(0, size[1], T):
            for tx in range(0, size[0], T):
                img.paste(rng.choice(tiles), (tx, ty))
    if "plank" in m:
        img = _jointed(img, m["plank"], rng)
    if "calm" in m:
        img = kit.calm(img, m["calm"])
    g = m["grade"]
    return kit.grade(img, g["sat"], tuple(g["mul"]), g["bright"], g["contrast"])


def _jointed(img: Image.Image, wide: int, rng: random.Random) -> Image.Image:
    """The boards with each one, `wide` pixels of it, slid along by itself, so that their ends don't fall in a pattern."""
    out = Image.new("RGBA", img.size)
    for x in range(0, img.width, wide):
        by = 2 * rng.randrange(T // 2)
        board = img.crop((x, 0, x + wide, img.height))
        out.paste(board, (x, by))
        out.paste(board.crop((0, T - by, wide, T)), (x, 0))
    return out


def _slid(mask: Image.Image, dx: int, dy: int) -> Image.Image:
    out = Image.new("L", mask.size)
    out.paste(mask, (dx, dy))
    return out


def _dim(img: Image.Image, where: Image.Image, k: float) -> None:
    img.paste(Image.new("RGBA", img.size, (14, 14, 18, 255)), (0, 0), kit.point(where, lambda v: v * k))


def _edged(img: Image.Image, name: str, small: Image.Image, seed: int, wheels: Image.Image | None = None) -> None:
    """Lay a material that has a pack's own edge (`rim`), and its worn middle inside that. `small` is its outline at the packs'
    1x, and `wheels` where a cart has worn through the middle to what is under it."""
    m = materials()[name]
    rim, left = rims.edge(small, m["rim"])
    ground = fill(img.size, name, seed)
    img.paste(ground, (0, 0), kit.resize(left, img.size))
    img.paste(kit.resize(rim, img.size), (0, 0), kit.resize(ImageChops.darker(left, rim.getchannel("A")), img.size))
    if "worn" in m:
        inner = _ragged(rims.within(small, m["worn"]["in"]), random.Random(seed + 50))
        _edged(img, m["worn"]["of"], ImageChops.darker(inner, small), seed + 50)
        if wheels:
            img.paste(ground, (0, 0), kit.resize(ImageChops.darker(wheels, small), img.size))


def put(img: Image.Image, s: Shape, seed: int) -> None:
    m, mask = materials()[s["of"]], shape(img.size, s, seed)
    if "rim" in m:
        small = rims.to_border(kit.resize(mask, (img.width // 2, img.height // 2)), 2)
        line = [(x // 2, y // 2) for x, y in s.get("line", [])]
        _edged(img, s["of"], small, seed, rims.ruts(small.size, line, s["ruts"] // 2, seed) if "ruts" in s else None)
        return
    img.paste(fill(img.size, s["of"], seed, s.get("box")), (0, 0), mask)
    if "lip" in m:
        _dim(img, ImageChops.subtract(mask, _slid(mask, 0, m["lip"])), 0.35)
    if "edge" in m:
        inner = mask
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            inner = ImageChops.darker(inner, _slid(mask, dx, dy))
        _dim(img, ImageChops.subtract(mask, inner), m["edge"])


def _wide(strip: Image.Image, width: int) -> Image.Image:
    """A strip carried on to the right by its own mirror, so its crest and its rim run on without a seam."""
    out = Image.new("RGBA", (width, strip.height))
    out.paste(strip, (0, 0))
    if width > strip.width:
        out.paste(strip.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (strip.width, 0))
    return out


def _bank(edge: list[int]) -> Image.Image:
    """The rim in open country: haze coming up over it, and stones and tufts in uneven knots, none of the ruin's coping."""
    rng, sheet, out, x = random.Random(SEED), kit.load(kit.ASH_B), valley.rim_haze(edge), 0
    while x < len(edge) - T:
        c, r = rng.choice(rim.STONES + rim.TUFTS)
        bit = kit.tile(sheet, c, r)
        bit = kit.grade(bit.crop(bit.getbbox()), 0.25, (0.93, 1.0, 1.1), 0.8, 0.8)
        foot = edge[x + bit.width // 2] + rng.randint(0, 9)
        out.alpha_composite(bit, (x, foot - bit.height))
        x += rng.choice((20, 26, 70, 110, 150))
    return out


def far(img: Image.Image, foot: int, walls: bool, along: int) -> None:
    """Today's low ground past the rim, its haze and its trees, with the rim at row `foot`; `walls` stands the ruin on it.
    `along` is how far to the right the view starts, so that two places don't look out on the same trees."""
    rng, ruin = random.Random(SEED), parts.ruin() if walls else canvas()
    edge = rim.edge(ruin)
    low = valley.lowland(rng, edge)
    low.alpha_composite(valley.trees(rng))
    low.alpha_composite(parts.behind(valley.drop(rng, edge, ruin), ruin.getchannel("A")) if walls else _bank(edge))
    low.alpha_composite(ruin)
    strip = _wide(low, along + img.width)
    img.alpha_composite(strip.crop((along, max(0, int(LIP) - foot), along + img.width, strip.height)))


def thing(name: str) -> Image.Image:
    """A loose thing of the ground's own, from `things` in materials.toml: a stone, a dead tree."""
    t = materials()["things"][name]
    sheet, k = kit.load(t["sheet"]), t.get("scale", 1)
    art = sheet.crop(tuple(t["box"]))
    if "foot" in t:
        foot, head = sheet.crop(tuple(t["foot"])), art
        art = Image.new("RGBA", (head.width, head.height + foot.height))
        art.paste(head, (0, 0))
        art.paste(foot, (0, head.height))
    g = t.get("grade", {"sat": 0.35, "mul": (0.93, 1.0, 1.1), "bright": 0.85, "contrast": 0.8})
    art = kit.grade(kit.resize(art, (art.width * k, art.height * k)), g["sat"], tuple(g["mul"]), g["bright"], g["contrast"])
    return _ramped(art, t["ramp"]) if "ramp" in t else art


def _ramped(img: Image.Image, ramp: Sequence[Sequence[int]]) -> Image.Image:
    """The drawing in the few colours of `ramp`, by how light each pixel is, and whole wherever it has any."""
    light = img.convert("L")
    bands = [kit.point(light, lambda v, c=c: ramp[min(len(ramp) - 1, v // STEP)][c]) for c in range(3)]
    return Image.merge("RGBA", (*bands, kit.point(img.getchannel("A"), lambda v: 255 if v else 0)))


def lost(img: Image.Image, foot: int) -> None:
    """Flat ground going off into the haze: all but gone at the top, clear from row `foot` down."""
    veil = Image.new("RGBA", img.size, (*valley.HAZE, 0))
    d = ImageDraw.Draw(veil)
    for y in range(foot):
        d.line(((0, y), (img.width, y)), fill=(*valley.HAZE, round(235 * (1 - y / foot) ** 0.8)))
    img.alpha_composite(veil)


def _stood(recipe: Recipe) -> list[tuple[Image.Image, int, int]]:
    """Each loose thing as it is pasted: its art, turned if it is, and where its left top corner comes; far first."""
    stood = sorted((y, x, name, how == "turned") for how in ("things", "turned") for name, at in recipe.get(how, {}).items()
                   for x, y in at)
    out: list[tuple[Image.Image, int, int]] = []
    for y, x, name, turned in stood:
        art = thing(name)
        left, top = x - art.width // 2, y - art.height
        out.append((art.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if turned else art, left, top))
    return out


def stones(size: Size, recipe: Recipe) -> Image.Image:
    """Where a ground with the ruin on it has stone, as a mask: the walls, what has fallen, the rocks along the rim and
    the loose things."""
    rng, ruin = random.Random(SEED), parts.ruin()
    edge = rim.edge(ruin)
    valley.lowland(rng, edge)   # this and the trees are rolled first, as in `far`, so the rocks land where they are drawn
    valley.trees(rng)
    rocks = rim.coping(rng, edge)
    rocks.alpha_composite(rim.strewn(rng, edge, ruin))
    rocks.alpha_composite(ruin)
    out = Image.new("RGBA", size)
    along = recipe.get("along", 0)
    out.alpha_composite(_wide(rocks, along + size[0]).crop((along, max(0, int(LIP) - recipe["far"]), along + size[0], rocks.height)))
    for art, left, top in _stood(recipe):
        out.alpha_composite(art.crop((max(0, -left), max(0, -top), art.width, art.height)), (max(0, left), max(0, top)))
    return kit.point(out.getchannel("A"), lambda v: 255 if v > 128 else 0)


def lay(size: Size, recipe: Recipe, worn: bool = False) -> Image.Image:
    """`worn`: with the shapes that the recipe marks `worn`, which are otherwise a piece of their own (worn.py)."""
    img = fill(size, recipe["floor"], SEED)
    for i, s in enumerate(recipe.get("shapes", [])):
        if worn or not s.get("worn"):
            put(img, s, SEED + i)
    if "haze" in recipe:
        lost(img, recipe["haze"])
    if "far" in recipe:
        far(img, recipe["far"], recipe.get("ruin", False), recipe.get("along", 0))
    for art, left, top in _stood(recipe):
        img.alpha_composite(art.crop((max(0, -left), max(0, -top), art.width, art.height)), (max(0, left), max(0, top)))
    return img


def air() -> Image.Image:
    """The ash in the air, clear between its specks: a tile the page repeats over a ground that is out of doors."""
    return kit.ash(AIR, SPECKS, SPECK, SEED)
