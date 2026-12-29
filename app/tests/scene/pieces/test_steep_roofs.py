"""The camp's roofs turn steep one a stage, each where it stands: no other house comes for them."""
import json
from typing import Any

import pytest

from tests.scene.pieces.blank import SCENE, build
from draw import kit   # tools/scene, on the path blank puts it on
from pieces import recipe, today

ROOFS = ("i-1/wood_roof", "i-0/lean_to", "i-0/shelter", "i-1/bay")
"""In the order they are rebuilt."""
PIECES = {"pole_roof": ("stage_2", "steep"), "opened_lean_to": ("built", "steep"), "opened_shelter": ("built", "steep"), "pole_bay": ("open", "steep")}
"""By a roof's piece: its low state and its steep one. The shelters' backs are named `_back` after them."""
TALLEST = 80
"""Under two people (28 to a person's half) and a half: the hall is 119."""


def rows() -> dict[str, dict[str, Any]]:
    return {r["record"]: r for r in map(json.loads, (SCENE / "pieces/scenes.jsonl").read_text().splitlines())}


def test_the_record_brings_no_house() -> None:
    row = rows()["i-3/steep_roofs_up"]
    assert (row["day"], row["night"]) == (None, None)


def sides(row: dict[str, Any], side: str) -> list[list[dict[str, str]]]:
    """The cases of each drawing of a row: a shelter's are its front and its back."""
    return row[side] if isinstance(row[side][0], list) else [row[side]]


@pytest.mark.parametrize("side", ["day", "night"])
def test_each_stage_turns_one_roof(side: str) -> None:
    table = rows()
    for stage, record in enumerate(ROOFS, 1):
        for cases in sides(table[record], side):
            steep = [c["when"] for c in cases if c["state"] in ("steep", "steep_back")]
            assert len(steep) == 1 and f"stage:steep_roofs>={stage}" in steep[0].split(" & "), record
            assert cases[0]["when"] == steep[0], record


@pytest.mark.skipif(not kit.TF.is_dir(), reason="the shelters are cut from the bought art")
@pytest.mark.parametrize("piece", PIECES)
def test_a_steep_roof_keeps_the_ground_of_the_low_one(piece: str) -> None:
    made, (low, steep) = recipe.states(build.recipes()[piece], [], {}), PIECES[piece]
    left, top, right, bottom = today.box({low: made[low]})
    x0, y0, x1, y1 = today.box({steep: made[steep]})
    assert (x0 >= left, x1 <= right, y1) == (True, True, bottom)
    assert top > y0 and bottom - y0 <= TALLEST
