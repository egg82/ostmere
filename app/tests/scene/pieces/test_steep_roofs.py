"""The camp's roofs turn steep one a stage, each where it stands: no other house comes for them."""
import json
from typing import Any

import pytest

from tests.scene.pieces.blank import SCENE
from pieces import roofs, today   # tools/scene, on the path blank puts it on

ROOFS = ("i-1/wood_roof", "i-0/lean_to", "i-0/shelter", "i-1/bay")
"""In the order they are rebuilt."""
LOW = {"day_three.daythree_made.rack_roof 1 | day_three.daythree_made.rack_roof 2": roofs.wood_roof,
       "day_three.daythree_made.bay": roofs.bay, "day_one.dayone_pieces.lean_to": roofs.lean_to}
"""The roofs that are drawn without the bought packs, by the layers of the low one."""
TALLEST = 80
"""Under two people (28 to a person's half) and a half: the hall is 119."""


def rows() -> dict[str, dict[str, Any]]:
    return {r["record"]: r for r in map(json.loads, (SCENE / "pieces/scenes.jsonl").read_text().splitlines())}


def test_the_record_brings_no_house() -> None:
    row = rows()["i-3/steep_roofs_up"]
    assert (row["day"], row["night"]) == (None, None)


@pytest.mark.parametrize("side", ["day", "night"])
def test_each_stage_turns_one_roof(side: str) -> None:
    table = rows()
    for stage, record in enumerate(ROOFS, 1):
        cases = table[record][side]
        assert isinstance(cases, list), record
        steep = [c["when"] for c in cases if c["state"] == "steep"]
        assert len(steep) == 1 and f"stage:steep_roofs>={stage}" in steep[0].split(" & "), record
        assert cases[0]["state"] == "steep", record


@pytest.mark.parametrize("low", LOW)
def test_a_steep_roof_keeps_the_ground_of_the_low_one(low: str) -> None:
    was, now = {"low": today.scene(low)}, {"steep": LOW[low]()}
    left, top, right, bottom = today.box(was)
    x0, y0, x1, y1 = today.box(now)
    assert (x0 >= left, x1 <= right, y1) == (True, True, bottom)
    assert top > y0 and bottom - y0 <= TALLEST
