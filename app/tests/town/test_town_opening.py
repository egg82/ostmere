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


@pytest.mark.parametrize("light", [Light.DAY, Light.NIGHT])
@pytest.mark.parametrize(("state", "stands"), [
    ({}, ("lying", 56, 152)), (UP, ("standing_front", 56, 152)), (LIT, ("crouching_right", 206, 235)),
    (LIT | {"done__make_stool": True}, ("sitting_front", 358, 259)),
])
def test_the_player_is_where_the_opening_has_them_by(state: dict[str, Any], stands: tuple[str, int, int], light: Light,
                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sheets, "STRETCHES", ("i-0",))
    seen = sheets.look(compiled(), light=light, state__player_is="town", **state)
    assert seen is not None
    assert [(f.pose, f.x, f.y) for f in seen.figures if f.person == "player"] == [stands]


@pytest.mark.parametrize(("after_dawn", "ordinary"), [(0, Light.DAY), (NIGHTFALL, Light.NIGHT)])
@pytest.mark.parametrize(("state", "dark"), [({}, True), ({"done__look_around": True}, False), ({"cart_news": True}, False)])
def test_it_is_dark_until_the_player_has_looked_round_whatever_the_hour_and_never_after_the_opening(
        state: dict[str, Any], dark: bool, after_dawn: int, ordinary: Light) -> None:
    made, dawn = compiled(), 50_000
    known = {f"state__{k}" if k == "cart_news" else k: v for k, v in state.items()}
    seen = town_light(made, sheets.facts(made, **known), Calendar(first_dawn=dawn, dawns=1), dawn + after_dawn)
    assert seen is (Light.DARK if dark else ordinary)


@pytest.mark.parametrize(("light", "stands"), [(Light.DAY, (358, 259)), (Light.NIGHT, (38, 242))])
def test_with_a_lean_to_they_sit_on_the_stool_by_day_and_lie_under_it_by_night(light: Light, stands: tuple[int, int],
                                                                               monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sheets, "STRETCHES", ("i-0",))
    built: dict[str, Any] = LIT | {"done__make_stool": True, "stage__build_lean_to": 1, "done__build_lean_to": True}
    seen = sheets.look(compiled(), light=light, state__player_is="town", **built)
    assert seen is not None
    assert [(f.x, f.y) for f in seen.figures if f.person == "player"] == [stands]
