"""A need's `times` may name in `cuts` the rates it multiplies, and each must be a rate."""
import json
from typing import Any

import pytest

from ashfall_app.design.effect_sheets import compile_effects
from tests.design.test_effect_targets import parse, read

LAMPS = ("iii-1/r_fat_galleries", "iii-6/r_room_lamps", "iv-5/r_oil_mine", "iv-5/r_oil_mine_shut", "iv-5/r_oil_reading")
GLAZED = (LAMPS[0], "iii-4/r_at_gallery", "iii-5/r_fed_gallery", "iii-5/r_fed_gallery_low", *LAMPS[1:])
NEED_TIMES = {"on": "need", "of": "fat", "op": "times", "per": None, "scope": "yard"}


@pytest.fixture(scope="module")
def files() -> dict[str, str]:
    return read()


def test_the_three_rates_carry_what_they_cut(files: dict[str, str]) -> None:
    effects = compile_effects(files, parse).effects
    cutting = {str(i): e.cuts for i, e in effects.items() if e.cuts}
    assert {i: cutting.pop(i) for i in ("iii-1/r_yard_panes", "iii-6/r_lamp_glass", "iii-6/r_lamp_glass_pick")} == {
        "iii-1/r_yard_panes": ("iii-1/r_colony_fat", "iii-2/r_cage_first"), "iii-6/r_lamp_glass": GLAZED, "iii-6/r_lamp_glass_pick": GLAZED}
    assert sorted(cutting) == sorted([*(f"iii-9/r_fed_hearth{low}" for low in ("", "_low")),
                                      *(f"after-the-ending/r_rim_out_{p}" for p in "post camp watch house gate stop halt wool".split()),
                                      *(f"after-the-ending/r_dune_slow_{p}" for p in "camp watch post house".split())])


@pytest.mark.parametrize(("extra", "says"), [
    ({"cuts": ["r_gone"]}, "names a rate that isn't there: r_gone"),
    ({"cuts": []}, "one rate or more"),
    ({"cuts": ["iii-1/r_colony_fat"], "acts": {"on": "store", "of": "fat", "op": "add", "per": "night"}}, "one rate or more")])
def test_a_planted_fault_in_cuts_is_said(files: dict[str, str], extra: dict[str, Any], says: str) -> None:
    row = {"id": "r_planted", "when": "always", "what": "x", "amount": 0.5, "source": "x", "acts": NEED_TIMES, **extra}
    faulty = compile_effects({**files, "iii-1/rates-9.jsonl": json.dumps(row)}, parse).problems
    assert len(faulty) == 1
    assert says in faulty[0]
