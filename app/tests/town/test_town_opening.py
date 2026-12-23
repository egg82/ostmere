"""Where i-0's own records put the player, from the first second on: never in a bed before there is a roof over it."""
from typing import Any

import pytest

from ashfall_app.game.drawn import Light
from tests.design.design_sheets import compiled
from tests.town import sheets

UP = {"stage__stand_up": 3, "done__stand_up": True}
LIT = UP | {"done__strike_fire": True}


@pytest.mark.parametrize("light", [Light.DAY, Light.NIGHT])
@pytest.mark.parametrize(("state", "stands"), [
    ({}, ("lying", 56, 152)), (UP, ("standing_front", 56, 152)), (LIT, ("crouching_right", 206, 235)),
    (LIT | {"done__make_stool": True}, ("sitting_front", 320, 309)),
])
def test_the_player_is_where_the_opening_has_them_by(state: dict[str, Any], stands: tuple[str, int, int], light: Light,
                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sheets, "STRETCHES", ("i-0",))
    seen = sheets.look(compiled(), light=light, state__player_is="town", **state)
    assert seen is not None
    assert [(f.pose, f.x, f.y) for f in seen.figures if f.person == "player"] == [stands]
