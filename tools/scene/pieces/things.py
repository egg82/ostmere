"""What people hold, from things.toml: a picture made as a recipe's state is, and the pixel of it that is in the hand."""
from __future__ import annotations

import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import TypedDict

from PIL import Image

from draw import kit
from pieces.recipe import MARK, State, burns_in, states

ICONS = "icons_8.13.20/tfcolor/tficons_limited_16.png"


@dataclass(frozen=True)
class Thing:
    art: Image.Image
    grip: tuple[int, int]
    hand: str
    seated: str = ""
    side: str = ""
    marked: bool = False
    """Its picture is the mark of what burns in it, if anything does (recipe.py)."""

    def seen_from(self, facing: str) -> Thing:
        return thing(self.side, self.marked) if self.side and facing in ("left", "right") else self


class Row(TypedDict, total=False):
    art: State
    grip: list[int]
    hand: str
    seated: str
    side: str


@cache
def table() -> dict[str, Row]:
    return tomllib.loads((Path(__file__).parent / "things.toml").read_text())


@cache
def burns(name: str) -> bool:
    """Whether what is held has anything in it that burns."""
    art = table()[name].get("art", "")
    if isinstance(art, Mapping):
        return "lit" in art
    return any(burns_in(text, lambda _: None) for text in ([art] if isinstance(art, str) else art))


@cache
def thing(name: str, marked: bool = False) -> Thing:
    row = table()[name]
    x, y = row.get("grip", [0, 0])
    made = states({"art": row.get("art", "")}, [kit.load(ICONS)], {})
    return Thing(made.get(f"{MARK}art", made["art"]) if marked else made["art"], (x, y), row.get("hand", "one"), row.get("seated", ""), row.get("side", ""), marked)
