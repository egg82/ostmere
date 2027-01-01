"""Recipes as data. A piece is a table of states, and a state is its layers from the back to the front, or a drawing.

    "1 | sub 0 0 8 8 | ramp iron | at 4 2"
    { rows = ".oo. obbo", o = "outline", b = "hide2" }

`{ today = "..." }` is what today's scene code draws (today.py).

What burns or gives light itself is marked where it is cut, by kind (ops.of) and, if need be, in a box: `| lit yellow+red`,
`| lit any 2 0 4 6`. The mark goes wherever the layer is used from then on, in other pieces and in people's hands too, until
`| unlit`. A drawing says `lit = "ab"`, its letters, and a picture of today's scene `lit = "yellow"`, its kinds, or
`flames = "state"`, the state that has only what burns in it. The night doesn't dim what is marked: build.py writes it once more
by itself, as <state>_flames.

A drawing's rows are parted by spaces or line ends: a letter is a pixel of the ink the table gives it, a dot is clear.

Positions count from the state's own corner, clear edges and all (a layer
placed left of it or above it moves the corner); only what is written out is trimmed.
First what the layer starts from, then operations (ops.py), then where it goes; `at` may be left out. It starts from a
part of the row by its number, an earlier state of the piece by name, another piece's state as `piece.state`, a picture made
for the game as `made name` (kit.MADE/pieces/name.png), or a plain shape: `rect w h ink`, `oval w h ink`, `ring w h ink`,
`line x0 y0 x1 y1 ink`. A state whose name starts with `_` is a step and is not written out."""
from __future__ import annotations

import inspect
from collections.abc import Callable, Mapping, Sequence

from PIL import Image, ImageDraw

from draw import kit
from pieces import today
from pieces.dress import OPS
from pieces.ops import CLEAR, Px, corner, of, remap, remap_colours
from pieces.palette import INKS, RAMPS

States = dict[str, Image.Image]
State = str | Sequence[str] | Mapping[str, str]
Placed = tuple[Image.Image, int, int]
NAMES = {"ink": INKS, "ramp": RAMPS}
"""What an operation's word may be, by the name of its parameter."""
SHAPES = ("rect", "oval", "ring", "line")
MARK = "_burns_"
"""Before a state's name: the step that is its picture with what burns in BURNS and all else black."""
BURNS: Px = (255, 0, 255, 255)
BLACK: Px = (0, 0, 0, 255)
SOLID = 192
IN_PLACE = frozenset({"swap", "ramp", "drop", "mul", "fade", "speck", "dust", "rim", "dots", "dress", "cloth", "ink", "soften", "weathered"})
"""The operations that move no pixel, so a mark takes only the shape they leave."""


def shape(words: list[str]) -> Placed:
    kind, ink, n = words[0], (*INKS[words[-1]], 255), [int(w) for w in words[1:-1]]
    if kind == "line":
        left, top = min(n[0], n[2]), min(n[1], n[3])
        img = Image.new("RGBA", (abs(n[0] - n[2]) + 1, abs(n[1] - n[3]) + 1))
        ImageDraw.Draw(img).line((n[0] - left, n[1] - top, n[2] - left, n[3] - top), fill=ink)
        return img, left, top
    img = Image.new("RGBA", (n[0], n[1]))
    draw = ImageDraw.Draw(img)
    box = (0, 0, n[0] - 1, n[1] - 1)
    if kind == "rect":
        draw.rectangle(box, fill=ink)
    else:
        draw.ellipse(box, fill=ink if kind == "oval" else None, outline=ink)
    return img, 0, 0


def drawing(table: Mapping[str, str]) -> Image.Image:
    """A small picture set down pixel by pixel."""
    lines = table["rows"].split()
    if len({len(line) for line in lines}) != 1:
        raise ValueError(f"a drawing's rows differ in length: {[len(line) for line in lines]}")
    img = Image.new("RGBA", (len(lines[0]), len(lines)))
    for y, line in enumerate(lines):
        for x, letter in enumerate(line):
            if letter != ".":
                img.putpixel((x, y), (*INKS[table[letter]], 255))
    return img


def words_for(op: Callable[..., Image.Image], words: Sequence[str]) -> list[int | float | str]:
    """An operation's words as the types it declares; a wrong number of them is a TypeError."""
    signature = inspect.signature(op, eval_str=True)
    for name, word in signature.bind(None, *words).arguments.items():
        if name in NAMES and word not in NAMES[name]:
            raise ValueError(f"{word} is not one of the colours {op.__name__} takes")
    types: list[object] = []
    for p in list(signature.parameters.values())[1:]:
        types += [p.annotation] * (len(words) if p.kind is p.VAR_POSITIONAL else 1)
    return [int(w) if t is int else float(w) if t is float else w for w, t in zip(words, types, strict=False)]


def lit(img: Image.Image, mark: Image.Image | None, kinds: str = "any", *box: str) -> Image.Image:
    """`mark` with the pixels of these kinds in it too. None: nothing was marked yet. A haze round a light isn't what burns."""
    x0, y0, w, h = map(int, box or (0, 0, *img.size))
    before, hits = mark.load() if mark else None, 0

    def change(x: int, y: int, p: Px) -> Px:
        nonlocal hits
        hit = x0 <= x < x0 + w and y0 <= y < y0 + h and p[3] >= SOLID and of(kinds, p)
        hits += hit
        return (*(BURNS if hit else kit.rgba(before, x, y) if before else BLACK)[:3], p[3])
    out = remap(img, change)
    if not hits:
        raise ValueError(f"no {kinds} pixels to mark as lit")
    return out


def flames(img: Image.Image, mark: Image.Image) -> Image.Image:
    """Only what burns in a picture, on a canvas of its size."""
    marked = mark.load()
    assert marked is not None
    return remap(img, lambda x, y, p: p if is_marked(kit.rgba(marked, x, y)) else CLEAR)


def is_marked(p: Px) -> bool:
    return p[3] > 0 and min(p[0], p[2]) - p[1] > 127


def burns_in(text: str, mark: Callable[[str], Image.Image | None]) -> bool:
    """Whether a layer has anything marked in it, by what it says and not by its pixels."""
    first, *steps = (s.split() for s in text.split("|"))
    on = first[0] not in (*SHAPES, "made") and mark(" ".join(first)) is not None
    for name, *_ in steps:
        on = name == "lit" or on and name != "unlit"
    return on


def layer(text: str, find: Callable[[str], Image.Image]) -> Placed:
    return marked_layer(text, find, lambda name: None)[0]


def marked_layer(text: str, find: Callable[[str], Image.Image], mark_of: Callable[[str], Image.Image | None]) -> tuple[Placed, Placed]:
    """A layer and its mark, which is black where nothing burns."""
    first, *steps = (s.split() for s in text.split("|"))
    mark = None if first[0] in (*SHAPES, "made") else mark_of(" ".join(first))
    if first[0] in SHAPES:
        img, x, y = shape(first)
    else:
        img, x, y = kit.made(f"pieces/{first[1]}") if first[0] == "made" else find(" ".join(first)), 0, 0
    for name, *words in steps:
        if name == "at":
            x, y = x + int(words[0]), y + int(words[1])
        elif name == "lit":
            mark = lit(img, mark, *words)
        elif name == "unlit":
            mark = None
        else:
            if name == "each":
                x, y = x + corner(words)[0], y + corner(words)[1]
            args = words_for(OPS[name], words)
            img, mark = OPS[name](img, *args), mark and (mark.copy() if name in IN_PLACE else OPS[name](mark, *args))
            if mark:
                mark.putalpha(img.getchannel("A"))
    return (img, x, y), (mark or remap_colours(img, lambda p: (0, 0, 0, p[3])), x, y)


def stack(layers: Sequence[Placed]) -> Image.Image:
    """The layers on a canvas just big enough for them."""
    left, top = min(0, *(x for _, x, _ in layers)), min(0, *(y for _, _, y in layers))
    out = Image.new("RGBA", (max(x + i.width for i, x, _ in layers) - left, max(y + i.height for i, _, y in layers) - top))
    for img, x, y in layers:
        out.alpha_composite(img, (x - left, y - top))
    return out


def states(recipe: Mapping[str, State], parts: Sequence[Image.Image], others: Mapping[str, States],
           drawn: States | None = None) -> States:
    """Every state of a piece, its steps too. `drawn` are the ones a function has made already."""
    done: States = dict(drawn or {})

    def find(name: str) -> Image.Image:
        if name.isdigit():
            return parts[int(name) - 1]
        piece, _, state = name.rpartition(".")
        return others[piece][state] if piece else done[name]

    def mark_of(name: str) -> Image.Image | None:
        piece, _, state = name.rpartition(".")
        return None if name.isdigit() else (others[piece] if piece else done).get(MARK + state)
    for name, said in recipe.items():
        texts = [said] if isinstance(said, str) else said
        if isinstance(texts, Mapping):
            done[name] = today.scene(texts["today"]) if "today" in texts else drawing(texts)
            burns = "lit" in texts
        else:
            done[name] = stack([layer(t, find) for t in texts])
            burns = any(burns_in(t, mark_of) for t in texts)
        if burns:
            done[MARK + name] = mark(texts, done[name], find, mark_of)
    return done


def mark(said: Sequence[str] | Mapping[str, str], img: Image.Image, find: Callable[[str], Image.Image],
         mark_of: Callable[[str], Image.Image | None]) -> Image.Image:
    """The mark of a state that is drawn already."""
    if not isinstance(said, Mapping):
        return stack([marked_layer(t, find, mark_of)[1] for t in said])
    if "today" in said:
        return lit(img, None, said["lit"])
    letters = said["rows"].split()
    return remap(img, lambda x, y, p: BURNS if letters[y][x] in said["lit"] else BLACK)
