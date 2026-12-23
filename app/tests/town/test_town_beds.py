"""i-5's beds, from the five records that ruling 532 made of the one: by day and night, and by what `frost_took` says."""
from typing import Any

import pytest

from ashfall_app.game.drawn import Light
from tests.design.design_sheets import compiled
from tests.town import sheets

SOWN = {"seen__SL22": True}
FROST = SOWN | {"seen__T4": True}
GONE = FROST | {"visited__T4": 1}


def beds(state: dict[str, Any], light: Light, monkeypatch: pytest.MonkeyPatch) -> list[tuple[str | None, int, int]]:
    monkeypatch.setattr(sheets, "STRETCHES", ("i-5",))
    seen = sheets.look(compiled(), light=light, **state)
    assert seen is not None
    return [(p.state, p.x, p.y) for p in seen.pieces if p.piece == "sown_beds"]


@pytest.mark.parametrize("light", [Light.DAY, Light.NIGHT])
@pytest.mark.parametrize(("state", "drawn"), [
    (SOWN, ["sown"]), (SOWN | {"days__SL22": 1}, ["sown"]), (SOWN | {"days__SL22": 2}, ["green"]),
    (FROST | {"state__frost_took": "none"}, ["green"]),
    *((FROST | {"state__frost_took": t}, [f"green_but_{t}", f"black_{t}"]) for t in ("row", "bed", "two_beds")),
    *((GONE | {"state__frost_took": t}, [f"green_but_{t}", f"bare_{t}"]) for t in ("row", "bed", "two_beds")),
])
def test_the_beds_look_as_far_as_they_have_come(state: dict[str, Any], drawn: list[str], light: Light, monkeypatch: pytest.MonkeyPatch) -> None:
    assert [s for s, _, _ in beds(state, light, monkeypatch)] == drawn


@pytest.mark.parametrize(("state", "light", "white"), [
    (SOWN | {"state__season": "clear"}, Light.NIGHT, False), (FROST | {"state__season": "clear"}, Light.DAY, False),
    (FROST | {"state__season": "clear"}, Light.NIGHT, True), (FROST | {"state__season": "clear", "state__deer_over": True}, Light.NIGHT, False)])
def test_the_ground_round_them_is_white_only_by_night_once_the_frost_has_come(state: dict[str, Any], light: Light, white: bool,
                                                                             monkeypatch: pytest.MonkeyPatch) -> None:
    drawn = [s for s, _, _ in beds(state | {"state__frost_took": "none"}, light, monkeypatch)]
    assert ("white" in drawn, drawn.count("green") + drawn.count("sown")) == (white, 1)


@pytest.mark.parametrize(("digs", "at"), [("stone", (206, 290)), ("stream", (628, 348))])
def test_every_part_of_them_is_where_she_digs(digs: str, at: tuple[int, int], monkeypatch: pytest.MonkeyPatch) -> None:
    dug = {"state__mary_digs": digs}
    frost = FROST | dug | {"state__frost_took": "bed", "state__season": "clear"}
    for state, parts in ((SOWN | dug, 1), (frost, 3), (frost | {"visited__T4": 1}, 3)):
        assert [(x, y) for _, x, y in beds(state, Light.NIGHT, monkeypatch)] == [at] * parts
