"""Where i-0's own records put the player, from the first second on: never in a bed before there is a roof over it."""
from typing import Any

import pytest

from ashfall_app.economy.plan import NIGHTFALL
from ashfall_app.game.calendar import Calendar
from ashfall_app.game.drawn import Light
from ashfall_app.game.town import town_light
from tests.design.design_sheets import compiled
from tests.town import sheets

UP = {"stage__stand_up": 3, "done__stand_up": True}
LIT = UP | {"done__strike_fire": True}


def player(state: dict[str, Any], light: Light, monkeypatch: pytest.MonkeyPatch) -> list[tuple[str | None, int, int]]:
    monkeypatch.setattr(sheets, "STRETCHES", ("i-0",))
    seen = sheets.look(compiled(), light=light, state__player_is="town", **state)
    assert seen is not None
    return [(f.pose, f.x, f.y) for f in seen.figures if f.person == "player"]


@pytest.mark.parametrize("light", [Light.DAY, Light.NIGHT])
@pytest.mark.parametrize(("state", "stands"), [({}, ("lying", 56, 152)), (UP, ("standing_front", 56, 152))])
def test_until_the_fire_is_lit_the_player_is_where_they_lay(state: dict[str, Any], stands: tuple[str, int, int], light: Light,
                                                            monkeypatch: pytest.MonkeyPatch) -> None:
    assert player(state, light, monkeypatch) == [stands]


STOOL = LIT | {"done__make_stool": True}
GIVEN = STOOL | {"done__give_stool": True}


@pytest.mark.parametrize("roof", [{}, {"stage__build_lean_to": 1, "done__build_lean_to": True}])
@pytest.mark.parametrize(("state", "idle"), [
    (LIT, ("crouching_right", 206, 235)), (STOOL, ("sitting_front", 358, 259)), (GIVEN, ("crouching_right", 230, 280))])
def test_with_nothing_in_hand_they_sit_on_the_stool_only_while_its_theirs(state: dict[str, Any], idle: tuple[str, int, int],
                                                                          roof: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    """Ruling 538: by the fire before there is one, and at the edge of the light once it is given away."""
    assert player(state | roof, Light.DAY, monkeypatch) == [idle]


@pytest.mark.parametrize("state", [LIT, STOOL, GIVEN])
def test_by_night_they_sleep_under_the_ruins_roof_until_there_is_a_lean_to(state: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    built = state | {"stage__build_lean_to": 1, "done__build_lean_to": True}
    assert [[(x, y) for _, x, y in player(s, Light.NIGHT, monkeypatch)] for s in (state, built)] == [[(56, 152)], [(38, 242)]]
    assert [[pose for pose, _, _ in player(s, Light.NIGHT, monkeypatch)] for s in (state, built)] == [["lying"], ["asleep"]]


@pytest.mark.parametrize(("after_dawn", "ordinary"), [(0, Light.DAY), (NIGHTFALL, Light.NIGHT)])
@pytest.mark.parametrize(("state", "dark"), [({}, True), ({"done__look_around": True}, False), ({"cart_news": True}, False)])
def test_it_is_dark_until_the_player_has_looked_round_whatever_the_hour_and_never_after_the_opening(
        state: dict[str, Any], dark: bool, after_dawn: int, ordinary: Light) -> None:
    made, dawn = compiled(), 50_000
    known = {f"state__{k}" if k == "cart_news" else k: v for k, v in state.items()}
    seen = town_light(made, sheets.facts(made, **known), Calendar(first_dawn=dawn, dawns=1), dawn + after_dawn)
    assert seen is (Light.DARK if dark else ordinary)
