"""iii-8's grey caps: act i's roof ash (day_eight) on each roof of the town, one state per roof, on a canvas of the whole
picture, laid over it."""
from __future__ import annotations

from collections.abc import Mapping

from PIL import Image

from pieces import build
from day_eight.dayeight_world import roof_ash
from draw import kit
from pieces import today
from pieces.recipe import States

TOWN = (960, 832)
GREY = ((139, 134, 130, 255), (118, 114, 113, 255))
"""Duller than the light cap of act i: its top and its lower edge."""
DEPTH = 5
"""Deeper than on act i's roofs: these are bigger, and at a phone's size two or three rows are a line."""
ROOFS: dict[tuple[str, str], tuple[tuple[int, int], int | None, int | None]] = {
    ("pole_roof", "stage_2"): ((149, 163), None, 40), ("pole_roof", "steep"): ((149, 163), None, 40),
    ("wood_shed", "built"): ((602, 340), None, None), ("stake_hut", "hut"): ((452, 167), None, 34),
    ("pole_bay", "open"): ((513, 176), None, None), ("pole_bay", "steep"): ((513, 176), None, None),
    ("small_huts", "stepped"): ((60, 286), None, None), ("small_huts", "larger"): ((90, 456), None, None),
    ("steep_roofs", "hall_low"): ((696, 222), None, None), ("steep_roofs", "low_whole"): ((696, 222), None, None),
    ("steep_roofs", "camp_whole"): ((696, 222), None, None), ("steep_roofs", "hall_half_thatch"): ((696, 222), 108, None),
    ("steep_roofs", "half_thatch"): ((696, 222), 108, None), ("timber_house", "whole"): ((390, 550), None, None),
    ("reading_room", "whole"): ((245, 545), None, None)}
"""By a piece and its state that has a roof: where it stands in the town, and how much of its drawing from the left and
from the top is roof (None: all)."""
FRONT: dict[str, tuple[str, str, tuple[int, int]]] = {
    "timber": ("timber_house", "whole", (390, 550)), "reading": ("reading_room", "whole", (245, 545)),
    "larder": ("larder_doors", "latched_larder", (114, 197)), "ladder": ("ladder", "ladder", (602, 340)),
    "peat": ("peat", "tall_stack", (602, 340))}
"""What may stand in front of a roof: a piece, its state and where."""
CUTS: dict[tuple[str, str], tuple[tuple[str, ...], ...]] = {
    ("reading_room", "whole"): (("timber",),), ("small_huts", "larger"): (("reading",),),
    ("pole_roof", "stage_2"): (("larder",),), ("pole_roof", "steep"): (("larder",),),
    ("wood_shed", "built"): (("ladder", "peat"), ("ladder",), ("peat",))}
"""The roofs that have a second cap or more, cut round what stands in front: laid over the picture, a cap would cross it."""


def _only(recipe: build.Recipe, states: set[str]) -> build.Recipe:
    """The recipe's `states` and the earlier ones that they start from."""
    wanted = set(states)
    for name, value in reversed(recipe.items()):
        if name in wanted and not isinstance(value, dict):
            wanted |= {layer.split("|")[0].split()[0] for layer in ([value] if isinstance(value, str) else value)}
    return {n: v for n, v in recipe.items() if n in wanted}


def _drawn(wanted: Mapping[str, set[str]]) -> dict[str, States]:
    """The wanted states as build.py writes them. No others are made, and the recipes are read once: a test of every
    piece has 4 s."""
    book, table = build.recipes(), {r["id"]: r for r in build.rows()}
    for piece, states in wanted.items():
        if table[piece].get("from") != "today":   # today's are cut to what holds every one of them
            book[piece] = _only(book.get(piece, {}), states)
    done: dict[str, States] = {}
    for name in build.in_order(sorted(wanted), book):
        done[name] = build.make(table[name], book, kit.TF, done)
    out: dict[str, States] = {}
    for piece in wanted:
        shown = {n: build.shown_as(table[piece], i) for n, i in done[piece].items() if not n.startswith("_")}
        box = today.box(shown) if table[piece].get("from") == "today" else None
        out[piece] = {n: i.crop(box) for n, i in shown.items()} if box else shown
    return out


def _cut(cap: Image.Image, art: Image.Image, at: tuple[int, int]) -> Image.Image:
    """`cap` without what `art`, standing at `at`, covers."""
    front = Image.new("L", TOWN)
    front.paste(art.getchannel("A"), (at[0] - art.width // 2, at[1] - art.height))
    out = cap.copy()
    out.paste((0, 0, 0, 0), mask=kit.resize(front, cap.size))
    return out


def roof_caps() -> States:
    out: States = {}
    wanted = [*ROOFS, *((p, s) for p, s, _ in FRONT.values())]
    drawn = _drawn({piece: {s for p, s in wanted if p == piece} for piece, _ in wanted})
    for (piece, state), ((x, y), right, bottom) in ROOFS.items():
        art = drawn[piece][state]
        roof = Image.new("RGBA", (art.width, art.height))
        roof.paste(art.crop((0, 0, right or art.width, bottom or art.height)))
        cap = kit.resize(roof_ash(roof, DEPTH, GREY), (art.width // 2, art.height // 2))
        canvas = Image.new("RGBA", (TOWN[0] // 2, TOWN[1] // 2))
        # Rounded up and left, so that no lit edge of the roof shows over its ash.
        canvas.paste(cap, ((x - art.width // 2) // 2, (y - art.height) // 2))
        out[f"cap_{piece}_{state}"] = canvas
        for fronts in CUTS.get((piece, state), ()):
            cut = canvas
            for front in fronts:
                other, shown, at = FRONT[front]
                cut = _cut(cut, drawn[other][shown], at)
            out[f"cap_{piece}_{state}_behind_{'_'.join(fronts)}"] = cut
    return out
