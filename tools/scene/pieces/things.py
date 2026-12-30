"""What people hold, from things.toml: a picture made as a recipe's state is, and the pixel of it that is in the hand."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import TypedDict

from PIL import Image

from draw import kit
from pieces.recipe import State, states

ICONS = "icons_8.13.20/tfcolor/tficons_limited_16.png"


@dataclass(frozen=True)
class Thing:
    art: Image.Image
    grip: tuple[int, int]
    hand: str
    seated: str = ""
    side: str = ""

    def seen_from(self, facing: str) -> Thing:
        return thing(self.side) if self.side and facing in ("left", "right") else self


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
def thing(name: str) -> Thing:
    row = table()[name]
    x, y = row.get("grip", [0, 0])
    made = states({"art": row.get("art", "")}, [kit.load(ICONS)], {})["art"]
    return Thing(made, (x, y), row.get("hand", "one"), row.get("seated", ""), row.get("side", ""))
