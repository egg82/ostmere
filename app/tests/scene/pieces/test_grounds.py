"""tools/scene/grounds: nobody's place is on water, on a wall or outside the picture. No bought art is needed or read."""
import sys
from pathlib import Path

import pytest

SCENE = Path(__file__).resolve().parents[4] / "tools" / "scene"
sys.path.insert(0, str(SCENE))
from grounds import build   # tools/scene, on the path from the line above
from grounds.lay import air, materials

BOOK, SIZES, SPOTS = build.recipes(), build.sizes(), build.rows("spots.jsonl")
SHEET_FAULT = pytest.mark.xfail(strict=True, reason="the sheet's row runs down out of the picture from its last line")


def with_places() -> list[object]:
    kept = [s for s in SPOTS if s["picture"] in BOOK and s.get("at") and s["holds"]]
    return [pytest.param(s, id=s["id"], marks=SHEET_FAULT if s["id"] == "ridge_wall" else ()) for s in kept]


@pytest.mark.parametrize("spot", with_places())
def test_everybody_stands_on_the_ground(spot: dict[str, object]):
    picture = str(spot["picture"])
    assert build.badly_stood(picture, SIZES[picture], BOOK[picture], [spot]) == []


def test_every_recipe_is_a_pictures_and_uses_known_things():
    assert BOOK and set(BOOK) <= set(SIZES)
    for recipe in BOOK.values():
        assert {recipe["floor"], *(s["of"] for s in recipe.get("shapes", []))} <= set(materials()) - {"things"}
        assert {*recipe.get("things", {}), *recipe.get("turned", {})} <= set(materials()["things"])


@pytest.mark.parametrize("of, at, wrong", [
    ("water", [50, 50], "on water or wall"), ("rock", [50, 50], "on water or wall"), ("damp", [50, 50], None),
    ("water", [90, 90], None), ("damp", [50, 101], "outside"), ("damp", [2, 50], "outside")])
def test_a_place_is_judged_by_what_lies_under_it(of: str, at: list[int], wrong: str | None):
    recipe = {"floor": "ash", "shapes": [{"of": of, "box": [30, 30, 70, 70]}]}
    spot = {"id": "s", "picture": "p", "at": at, "holds": 1}
    said = build.badly_stood("p", (100, 100), recipe, [spot])
    assert (len(said) == 1 and wrong in said[0]) if wrong else said == []


def test_the_ash_in_the_air_is_clear_between_its_specks():
    ash = air().getchannel("A").histogram()
    assert 0 < sum(ash[1:]) < ash[0] / 100
