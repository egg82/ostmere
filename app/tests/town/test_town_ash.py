"""The ash in the air (ruling 526): over a picture while its `ash` holds, and never indoors."""
from ashfall_app.game.drawn import BoxView, Light
from ashfall_app.game.town import drawn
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
