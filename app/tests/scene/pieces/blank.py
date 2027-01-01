"""Every piece made from blank parts with the painting left out: what its drawings are called, without any bought art."""
import sys
from collections.abc import Iterable
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

SCENE = Path(__file__).resolve().parents[4] / "tools" / "scene"
sys.path.insert(0, str(SCENE))
from pieces import build, figures, recipe, things, today   # tools/scene, on the path from the line above
from pieces.people import beds


def stones(size: tuple[int, int], recipe: object) -> Image.Image:
    """In place of `grounds.lay.stones`, whose walls are cut from a pack: one wall across the town."""
    mask = Image.new("L", size, 0)
    mask.paste(255, (0, size[1] // 2, size[0], size[1] * 3 // 4))
    return mask


def bedroll() -> Image.Image:
    """In place of `beds.bedroll`, which is cut from a pack."""
    return Image.new("RGBA", (25, 16), (150, 90, 40, 255))


def drawings(monkeypatch: pytest.MonkeyPatch, wanted: Iterable[str]) -> dict[str, set[str]]:
    """The files the build writes for each of these pieces, without their `.png`."""
    done = states(monkeypatch, wanted)
    return {p: {n for n in names if not n.startswith("_")} | {
        build.flames_name(n.removeprefix(recipe.MARK), build.loops(names)) for n in names if n.startswith(recipe.MARK) and not n.startswith(f"{recipe.MARK}_")}
        for p, names in done.items()}


def blank_art(monkeypatch: pytest.MonkeyPatch) -> None:
    """In place of every bought sheet: one of a single colour."""
    def cut(part: build.Row, packs: Path) -> Image.Image:
        _, _, width, height = part.get("box") or (0, 0, 256, 256)
        return Image.new("RGBA", (width, height), (40, 60, 200, 255))

    def sheet(rel: str) -> Image.Image:
        return Image.new("RGBA", (256, 256), (150, 90, 40, 255))   # an animal's brown: a recolour refuses a sheet without it

    monkeypatch.setattr(build, "cut", cut)
    monkeypatch.setattr(build.kit, "load", sheet)


def states(monkeypatch: pytest.MonkeyPatch, wanted: Iterable[str]) -> dict[str, recipe.States]:
    """Every state of each of these pieces, its steps and marks too."""
    blank = Image.new("RGBA", (78, 144), (40, 60, 200, 255))
    held = things.Thing(Image.new("RGBA", (3, 9), "red"), (1, 4), "one")

    def painted(*asked: object) -> Image.Image:
        return blank

    def mark(*asked: object) -> Image.Image:
        return Image.new("RGBA", blank.size, recipe.BURNS)

    def thing(name: str, marked: bool = False) -> things.Thing:
        return replace(held, art=Image.new("RGBA", held.art.size, recipe.BURNS)) if marked and things.burns(name) else held

    def worn(who: figures.Figure, chain: str, *asked: object) -> figures.Figure:
        return who   # a wear changes pixels, not names

    def common(who: figures.Figure, cover: str) -> recipe.States:
        if who.marked:
            return every(who, cover)
        if not poses:
            poses.update(every(who, cover))
        return dict(poses)   # everybody has the same ones
    every, poses = figures.common, recipe.States()

    def one_colour(width: int, height: int, dot: object) -> Image.Image:
        return Image.new("RGBA", (width, height), (200, 60, 30, 255))   # a flame's red: a light is refused without it
    blank_art(monkeypatch)
    for name in ("layer", "stack", "drawing"):
        monkeypatch.setattr(recipe, name, painted)
    monkeypatch.setattr(recipe, "mark", mark)
    monkeypatch.setattr(today, "scene", painted)
    monkeypatch.setattr(beds, "bedroll", bedroll)
    monkeypatch.setattr(figures, "thing", thing)
    monkeypatch.setattr(figures, "worn", worn)
    monkeypatch.setattr(figures, "common", common)
    for module in [m for name, m in sys.modules.items() if name.startswith("pieces.forms") and hasattr(m, "painted")]:
        monkeypatch.setattr(module, "painted", one_colour)
    book, table = build.recipes(), {r["id"]: r for r in build.rows()}
    done: dict[str, Any] = {}
    pieces = sorted(set(wanted) - set(build.not_made()["missing"]))
    for piece in build.in_order(pieces, book):
        done[piece] = build.make(table[piece], book, Path("no-packs"), done)
    return {p: done[p] for p in pieces}
