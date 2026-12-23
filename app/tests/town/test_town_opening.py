"""Where i-0's own records put the player, from the first second on: never in a bed before there is a roof over it."""
from typing import Any

import pytest

from ashfall_app.economy.plan import NIGHTFALL
from ashfall_app.game.calendar import Calendar
from ashfall_app.game.drawn import Layer, Light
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


@pytest.mark.parametrize("light", [Light.DARK, Light.DAY, Light.DUSK, Light.NIGHT])
@pytest.mark.parametrize(("state", "stands"), [({}, ("lying", 56, 152)), (UP, ("standing_front", 56, 152))])
def test_until_the_fire_is_lit_the_player_is_where_they_lay(state: dict[str, Any], stands: tuple[str, int, int], light: Light,
                                                            monkeypatch: pytest.MonkeyPatch) -> None:
    assert player(state, light, monkeypatch) == [stands]


STOOL = LIT | {"done__make_stool": True}
GIVEN = STOOL | {"done__give_stool": True}


@pytest.mark.parametrize("roof", [{}, {"stage__build_lean_to": 1, "done__build_lean_to": True}])
@pytest.mark.parametrize(("state", "idle"), [
    (LIT, ("crouching_right", 206, 235)), (STOOL, ("sitting_front", 364, 254)), (GIVEN, ("crouching_right", 230, 280))])
def test_with_nothing_in_hand_they_sit_on_the_stool_only_while_its_theirs(state: dict[str, Any], idle: tuple[str, int, int],
                                                                          roof: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    """Ruling 538: by the fire before there is one, and at the edge of the light once it is given away."""
    assert player(state | roof, Light.DAY, monkeypatch) == [idle]


@pytest.mark.parametrize("state", [LIT, STOOL, GIVEN])
def test_by_night_they_sleep_under_the_ruins_roof_until_there_is_a_lean_to(state: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    built = state | {"stage__build_lean_to": 1, "done__build_lean_to": True}
    assert [[(x, y) for _, x, y in player(s, Light.NIGHT, monkeypatch)] for s in (state, built)] == [[(56, 152)], [(38, 242)]]
    assert [[pose for pose, _, _ in player(s, Light.NIGHT, monkeypatch)] for s in (state, built)] == [["lying"], ["asleep"]]


@pytest.mark.parametrize("light", [Light.DARK, Light.DUSK])
@pytest.mark.parametrize("state", [LIT, STOOL, GIVEN])
def test_they_are_up_in_the_dark_and_at_dusk_as_by_day(state: dict[str, Any], light: Light, monkeypatch: pytest.MonkeyPatch) -> None:
    """Ruling 547a."""
    built = state | {"stage__build_lean_to": 1, "done__build_lean_to": True}
    assert player(built, light, monkeypatch) == player(built, Light.DAY, monkeypatch) != player(built, Light.NIGHT, monkeypatch)


NOON, NINE = 7 * 3_600, 16 * 3_600
"""After a dawn at five."""
STORY = (("done__look_around", Light.DAY), ("seen__t_settled", Light.DUSK), ("seen__t_nightfall", Light.NIGHT), ("seen__t_morning", Light.DAY),
         ("seen__t_dusk_2", Light.DUSK), ("seen__t_night_2", Light.NIGHT), ("seen__t_morning_3", Light.DAY))
"""What each step of the opening leaves the light at (ruling 547a)."""


def lit(after_dawn: int, **known: Any) -> Light:
    made, dawn = compiled(), 50_000
    return town_light(made, sheets.facts(made, **known), Calendar(first_dawn=dawn, dawns=1), dawn + after_dawn)


@pytest.mark.parametrize("begun", [NOON, NINE])
def test_the_opening_is_lit_by_its_story_whatever_the_hour(begun: int) -> None:
    steps = [dict.fromkeys((name for name, _ in STORY[:n]), True) for n in range(len(STORY) + 1)]
    assert [lit(begun, **known) for known in steps] == [Light.DARK, *(light for _, light in STORY)]


@pytest.mark.parametrize(("after_dawn", "clock"), [(0, Light.DAY), (NIGHTFALL, Light.NIGHT)])
def test_after_the_opening_it_is_lit_by_the_clock(after_dawn: int, clock: Light) -> None:
    assert lit(after_dawn, state__cart_news=True) is clock


DUSKED = LIT | {"done__evening": True, "seen__t_settled": True}


@pytest.mark.parametrize(("state", "light", "there"), [
    (LIT, Light.DAY, False), (DUSKED, Light.DUSK, True), (DUSKED | {"seen__t_nightfall": True}, Light.NIGHT, True),
    (DUSKED | {"seen__t_nightfall": True, "seen__t_morning": True}, Light.MORNING, False),
    (DUSKED | {"seen__t_morning": True, "seen__t_dusk_2": True, "seen__t_night_2": True}, Light.NIGHT, False)])
def test_the_light_on_the_ridge_is_there_from_the_first_dusk_until_its_morning(state: dict[str, Any], light: Light, there: bool,
                                                                               monkeypatch: pytest.MonkeyPatch) -> None:
    """It lies in the ground's light, under the wash, as today's grade lies over it."""
    monkeypatch.setattr(sheets, "STRETCHES", ("i-0",))
    seen = sheets.look(compiled(), light=light, state__player_is="town", **state)
    assert seen is not None
    assert [p.layer for p in seen.pieces if p.piece == "ridge_light"] == ([Layer.GROUND_LIGHT] if there else [])
