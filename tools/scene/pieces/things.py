"""What people hold, from things.toml: a picture made as a recipe's state is, and the pixel of it that is in the hand."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from PIL import Image

from draw import kit
from pieces.recipe import states

ICONS = "icons_8.13.20/tfcolor/tficons_limited_16.png"


@dataclass(frozen=True)
class Thing:
    art: Image.Image
    grip: tuple[int, int]
    hand: str


@cache
def table() -> dict[str, dict[str, object]]:
    return tomllib.loads((Path(__file__).parent / "things.toml").read_text())


@cache
def thing(name: str) -> Thing:
    row = table()[name]
    grip, art = row["grip"], row["art"]
    assert isinstance(grip, list) and isinstance(art, (str, list, dict))
    made = states({"art": art}, [kit.load(ICONS)], {})["art"]
    return Thing(made, (int(grip[0]), int(grip[1])), str(row.get("hand", "one")))
