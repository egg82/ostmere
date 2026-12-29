"""What lies over what where the layers alone don't say it: one row's two pieces on two layers, as today's picture has them."""
import pytest

from ashfall_app.game.drawn import Layer, Light
from tests.design.design_sheets import compiled
from tests.town.sheets import look, one, shows, spot, thing, town

SPOTS = [spot("yard", 0, (100, 100), None)]


def test_a_row_of_several_pieces_may_lay_each_on_its_own_layer() -> None:
    stone = thing("stone", "yard")
    record = (stone[0], stone[1] | {"piece": ["flat_stone", "ground_ring"]})
    rows = [shows("i-1/stone", ["set", "patch"]) | {"layer": ["standing", "ground"]}, shows("i-1/glow", "red") | {"layer": "ground_light"}]
    seen = look(town(scene=[record, thing("glow", "yard")], spots=SPOTS, scenes=rows))
    assert seen is not None
    assert [(p.piece, p.layer) for p in seen.pieces] == [("ground_ring", Layer.GROUND), ("glow", Layer.GROUND_LIGHT), ("flat_stone", Layer.STANDING)]


def test_each_of_several_pieces_may_go_by_cases_of_its_own() -> None:
    hut = thing("hut", "yard")
    record = (hut[0], hut[1] | {"piece": ["hut", "hut"]})
    cases = [[{"when": "x", "state": f"steep{of}"}, {"when": "always", "state": f"low{of}"}] for of in ("", "_back")]
    row = shows("i-1/hut", None) | {"day": cases, "layer": ["standing", "ground"]}
    for x, pitch in ((False, "low"), (True, "steep")):
        seen = look(town(scene=[record], spots=SPOTS, scenes=[row], states=["x"]), state__x=x)
        assert seen is not None
        assert [(p.state, p.layer) for p in seen.pieces] == [(f"{pitch}_back", Layer.GROUND), (pitch, Layer.STANDING)]


def test_the_cracks_run_under_the_flat_stone_and_over_the_ash_round_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("tests.town.sheets.STRETCHES", ("i-0", "i-1"))
    seen = look(compiled(), light=Light.NIGHT, state__player_is="town", stage__stand_up=3, done__stand_up=True, done__clear_spot=True,
                stage__clear_spot=2, done__strike_fire=True, seen__t_nightfall=True, state__cart_news=True, seen__B5=True)
    assert seen is not None
    drawn = [p.piece for p in seen.pieces]
    assert drawn.index("clean_ground_ring") < drawn.index("crack_glow") < drawn.index("flat_stone")


def test_what_lies_over_the_whole_picture_is_there_while_only_a_part_of_it_shows_and_is_over_all_that_stands() -> None:
    rows = [shows("i-1/fog", "camp") | {"layer": "cover", "foot": [480, 832]}]
    pictures = [one("town") | {"views": [{"when": "always", "size": [480, 288]}]}]
    seen = look(town(scene=[thing("fog", "whole"), thing("stone", "yard")], spots=[*SPOTS, spot("whole", 0, (480, 416), None)], scenes=[*rows, shows("i-1/stone", "set")], pictures=pictures))
    assert seen is not None
    assert [(p.piece, p.x, p.y, p.layer) for p in seen.pieces] == [("stone", 100, 100, Layer.STANDING), ("fog", 480, 832, Layer("cover"))]
