"""The disc of light a recipe lays round a lamp has the lamp's lit glass in its middle. The disc is the `oval` in a
light's ink; the glass is what is drawn after it, in the colours the lamps' glass is drawn in. The lamps are bought
art, so without the packs there is nothing to measure."""
from collections.abc import Iterator

import pytest
from PIL import Image

from tests.scene.pieces.blank import build
from draw import kit   # tools/scene, on the path blank puts it on
from pieces import recipe

LIGHTS = {"glow", "frost1"}
"""A disc's ink: a lamp's, and a blue lamp's."""
GLASS = {(223, 197, 11), (236, 254, 252), (136, 160, 184), (255, 133, 38), (255, 210, 84), (255, 233, 212),
         (240, 232, 204), (255, 226, 154), (255, 179, 71)}
"""The lit glass of the road lamp (lit and blue), the rack's lamp and the leaded lamp."""
NO_LAMP = {("thin_smoke", "leaning_red"), ("worn_posts", "two_boards_lamp"), ("stone_rooms", "lit")}
"""States with such a disc and no lamp drawn in it: embers under smoke, light on boards, a hearth."""

BOOK = build.recipes()
Disc = tuple[int, int, int, int]
"""Left, top, width, height, from the corner of the state that lays it."""


def discs(piece: str, text: str, inside: tuple[str, ...] = ()) -> list[Disc]:
    """The discs one layer lays, its own or a step's."""
    first, *steps = (s.split() for s in text.split("|"))
    moves = [w for name, *words in steps if name in ("at", "each") for w in (words if name == "each" else [",".join(words)])]
    ats = [tuple(int(n) for n in m.split(",")) for m in moves] or [(0, 0)]
    if first[0] == "oval":
        return [(x, y, int(first[1]), int(first[2])) for x, y in ats] if first[3] in LIGHTS else []
    held = BOOK[piece].get(first[0])
    if held is None or isinstance(held, dict) or first[0] in inside:   # a function may draw a name again
        return []
    layers = [held] if isinstance(held, str) else held
    inner = [d for t in layers for d in discs(piece, t, (*inside, first[0]))]
    if not inner:
        return []
    placed = [recipe.layer(t, lambda name: made(piece)[name]) for t in layers]
    left, top = min(0, *(x for _, x, _ in placed)), min(0, *(y for _, _, y in placed))
    return [(x + dx - left, y + dy - top, w, h) for x, y in ats for dx, dy, w, h in inner]


def lit_states() -> Iterator[tuple[str, str]]:
    """Every state that is written out and lays a disc."""
    for piece, book in BOOK.items():
        for state, layers in book.items():
            if not state.startswith("_") and not isinstance(layers, dict):
                if any(discs(piece, t) for t in ([layers] if isinstance(layers, str) else layers)):
                    yield piece, state


DONE: dict[str, recipe.States] = {}


def made(piece: str) -> recipe.States:
    table = {r["id"]: r for r in build.rows()}
    for p in build.in_order([piece], BOOK):
        if p not in DONE:
            DONE[p] = build.make(table[p], BOOK, kit.TF, DONE)
    return DONE[piece]


def glass(img: Image.Image) -> Iterator[tuple[int, int]]:
    """The pixels of a drawing that are lit glass."""
    pixels = img.load()
    assert pixels is not None
    for x in range(img.width):
        for y in range(img.height):
            r, g, b, a = kit.rgba(pixels, x, y)
            if a == 255 and (r, g, b) in GLASS:
                yield x, y


def off(piece: str, state: str) -> list[tuple[float, float]]:
    """How far right and down each disc's middle is from the middle of the glass in it."""
    texts = BOOK[piece][state]
    texts = [texts] if isinstance(texts, str) else list(texts)
    last = max(n for n, t in enumerate(texts) if discs(piece, t))
    placed = [recipe.layer(t, lambda name: find(piece, name)) for t in texts]
    left, top = min(0, *(x for _, x, _ in placed)), min(0, *(y for _, _, y in placed))
    lit = [(x - left + i, y - top + j) for img, x, y in placed[last + 1:] for i, j in glass(img)]
    out: list[tuple[float, float]] = []
    for x, y, w, h in (d for t in texts for d in discs(piece, t)):
        x, y = x - left, y - top
        inside = [(i, j) for i, j in lit if x <= i < x + w and y <= j < y + h]
        assert inside, f"{piece}.{state}: a disc at {x},{y} with no lit glass in it"
        xs, ys = [i for i, _ in inside], [j for _, j in inside]
        out.append((x + w / 2 - (min(xs) + max(xs) + 1) / 2, y + h / 2 - (min(ys) + max(ys) + 1) / 2))
    return out


def find(piece: str, name: str) -> Image.Image:
    other, _, state = name.rpartition(".")
    return made(other or piece)[state if other else name]


@pytest.mark.skipif(not kit.TF.is_dir(), reason="the lamps are the bought art's")
def test_a_disc_of_light_has_its_lamps_glass_in_its_middle():
    states = set(lit_states())
    assert states >= NO_LAMP
    found = {f"{p}.{s}": off(p, s) for p, s in sorted(states - NO_LAMP)}
    wrong = {k: o for k, o in found.items() if any(abs(d) > 0.5 for xy in o for d in xy)}
    assert len(states - NO_LAMP) >= 10 and not wrong, wrong
