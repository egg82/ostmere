"""The ash in the air (rulings 526, 542): over a picture while its `ash` holds, never indoors, and as much as the season says."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert_drawn import picture as wired
from ashfall_app.api.game.names import Names
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import StateId
from ashfall_app.design.targets import whole
from ashfall_app.game.drawn import BoxView, Light
from ashfall_app.game.town import drawn
from tests.api.reset.view_made import made_view
from tests.design.design_sheets import compiled
from tests.town.sheets import facts, look, one, town

VIEWS = [{"when": "grown", "size": [576, 352]}, {"when": "always", "size": [480, 288]}]


def test_it_is_over_all_that_shows_until_the_story_ends_it() -> None:
    made = town(states=["grown", "over"], pictures=[one("town") | {"views": VIEWS, "ash": "!over"}])
    seen = [look(made), look(made, state__grown=True), look(made, state__grown=True, state__over=True)]
    assert [s and s.ash for s in seen] == [(BoxView(0, 0, 480, 288),), (BoxView(0, 0, 576, 352),), ()]


def test_it_is_over_the_parts_that_the_picture_names_and_no_others() -> None:
    """Ruling 542a."""
    made = town(states=["over"], pictures=[one("town") | {"ash": "!over", "ash_over": [[0, 0, 60, 40], [60, 20, 90, 40]]}])
    seen, ended = look(made), look(made, state__over=True)
    assert seen and ended and (seen.ash, ended.ash) == ((BoxView(0, 0, 60, 40), BoxView(60, 20, 90, 40)), ())


def seasons(**falls: int) -> Catalogue:
    made = town(states=["over", "weather"], pictures=[one("town", "480 x 288") | {"ash": "!over"}])
    weather = StateId("weather")
    return replace(made, states={**made.states, weather: replace(made.states[weather], ash=falls)})


@pytest.mark.parametrize(("weather", "over", "amount"), [(None, False, 1), ("thin", False, 2), ("thick", False, 5), ("none", False, 0), ("thick", True, 0)])
def test_the_season_says_how_much_and_the_pictures_own_condition_comes_first(weather: str | None, over: bool, amount: int) -> None:
    """Ruling 542b. Before the season has a value it is the opening's amount."""
    seen = look(seasons(thin=2, thick=5, none=0), state__weather=weather, state__over=over)
    assert seen is not None
    assert (seen.ash_amount, seen.ash) == (amount, (BoxView(0, 0, 480, 288),) if amount else ())


def test_the_amount_is_on_the_wire_with_the_picture() -> None:
    seen = look(seasons(thick=5), state__weather="thick")
    assert seen is not None
    assert wired(Names(made_view()), seen).ash_amount == 5


def test_the_real_season_has_its_three_amounts() -> None:
    made = compiled()
    seen = [drawn(made, facts(made, state__season=s), "road", Light.DAY) for s in ("still", "drift", "clear")]
    assert [s and s.ash_amount for s in seen] == [1, 3, 0]


def test_an_amount_that_is_not_whole_is_refused() -> None:
    """The page lays so many sheets of it over one another."""
    assert whole(3) == 3
    with pytest.raises(ValueError, match="not a whole number"):
        whole(1.5)


def test_a_picture_without_the_field_has_none() -> None:
    seen = look(town(pictures=[one("town")]))
    assert seen is not None and seen.ash == ()


def test_the_real_pictures_have_it_out_of_doors_alone() -> None:
    made = compiled()
    names = [s.id for s in made.screens if s.kind == "pictures"]
    seen = {name: got for name in names if (got := drawn(made, facts(made), name, Light.DAY))}
    over = {name: got.ash for name, got in seen.items()}
    whole = {name for name, got in seen.items() if got.ash == (BoxView(0, 0, got.width, got.height),)}
    assert {"town", "slope", "road", "stream"} <= whole
    assert {name for name, boxes in over.items() if not boxes} >= {"hall", "cellar", "gallery", "low_room", "office", "deep_stacks"}
    assert {name: len(boxes) for name, boxes in over.items() if boxes and name not in whole} == {"lift_head": 3, "gatehouse": 4}
    ended = [drawn(made, facts(made, state__stone_held=True), name, Light.DAY) for name in names]
    assert [s.ash for s in ended if s] == [()] * len(over)
