"""A piece's states as today's scene code draws them: the functions are called, never copied.

    { today = "day_three.daythree_fire.hearth 1 @0 | day_three.daythree_fire.pot" }

Layers from the back to the front, each a function under tools/scene and its words: a number, `walls` for the ruin's
outline, a word in capitals the function's module's constant of that name, another word as it stands, or `@n` for the n-th picture of the several that it returns. They draw on the whole scene at its own scale, so a
piece's states are cut out by one box and stay in register; the middle of that box's bottom edge is the piece's foot.

Layers joined by `+` instead of `|` are lights: today's page screens each over the scene in turn, and the one picture they
make is screened once, so it has to hold their screen."""
from __future__ import annotations

import importlib
from collections.abc import Mapping
from typing import Any

from PIL import Image, ImageChops


def layer(text: str) -> Image.Image:
    path, *words = text.split()
    module, _, name = path.rpartition(".")
    picked = [int(w[1:]) for w in words if w.startswith("@")]
    at = importlib.import_module(module)
    made: Any = getattr(at, name)(*[getattr(at, w) if w.isupper() else word(w) for w in words if not w.startswith("@")])
    return made[picked[0]] if picked else made


def word(text: str) -> float | str | Image.Image:
    if text == "walls":
        from draw import parts
        return parts.ruin().getchannel("A")
    if text.isdigit():
        return int(text)
    return float(text) if text.replace(".", "", 1).isdigit() else text


def scene(text: str) -> Image.Image:
    """The state on the whole scene."""
    if "+" in text:
        return screened([layer(t) for t in text.split("+")])
    first, *rest = [layer(t) for t in text.split("|")]
    out = first.copy()
    for img in rest:
        out.alpha_composite(img)
    return out


def screened(lights: list[Image.Image]) -> Image.Image:
    """p = 1 - (1 - p1)(1 - p2), with p = colour x alpha, and the same for alpha."""
    first, *rest = [i.convert("RGBa") for i in lights]
    for img in rest:
        first = Image.merge("RGBa", [ImageChops.screen(a, b) for a, b in zip(first.split(), img.split())])
    return first.convert("RGBA")


def box(made: Mapping[str, Image.Image]) -> tuple[int, int, int, int]:
    """What holds every state."""
    boxes = [b for i in made.values() if (b := i.getchannel("A").getbbox())]
    if len(boxes) != len(made) or not boxes:
        raise ValueError(f"today's code drew nothing for one of {sorted(made)}")
    return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)


def foot(made: Mapping[str, Image.Image]) -> list[int]:
    left, _, right, bottom = box(made)
    return [(left + right) // 2, bottom]
