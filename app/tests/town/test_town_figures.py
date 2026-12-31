"""SC58, SC59 and ruling 6: who stands where."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.source import Json
from ashfall_app.design.conditions import Value
from ashfall_app.design.evaluate import first
from ashfall_app.design.ids import PersonId, StateId
from ashfall_app.game.drawn import FigureView, Light
from ashfall_app.game.town.now import Now
from tests.town.sheets import Rows, facts, look, person, side, spot, town, where

SPOTS = [spot("fire", 1, (100, 100), None), spot("bed", 2, (200, 200)), spot("wall", 4, (300, 300)),
         spot("gate", 2, (50, 50), where="post"), spot("follows", 0, row=None) | {"picture": None, "at": None}]
ANN = PersonId("ann")
PAGES = [{"place": "town", "name": "Town", "opens": "always", "picture": "town"},
         {"place": "post", "name": "Post", "opens": "seen:built", "picture": "post"}]


def test_the_first_record_that_holds_gives_spot_pose_and_sprite() -> None:
    made = town([person("ann", side("bed", "sits"), when="seen:x", piece="ann_older"),
                 person("ann", side("fire"), piece="ann_young"), person("ann", side("wall"))], SPOTS)
    young, older = look(made), look(made, seen__x=True)
    assert young is not None and older is not None
    assert young.figures == (FigureView(ANN, "ann_young", "is stands", 100, 100, "ann_young"),)
    assert older.figures == (FigureView(ANN, "ann_older", "is sits", 200, 200, "ann_older"),)


def test_the_latest_stretch_is_looked_at_first() -> None:
    made = town([person("ann", side("fire")), person("ann", side("wall"), at="i-2")], SPOTS)
    assert where(made) == {"ann": (300, 300)}


def test_with_no_piece_of_its_own_the_sprite_is_the_persons() -> None:
    seen = look(town([person("ann", side("fire"))], SPOTS))
    assert seen is not None and [f.sprite for f in seen.figures] == ["ann"]


def test_the_pose_is_the_pieces_where_the_record_has_one() -> None:
    made = town([person("ann", side("fire"), piece="ann_young"), person("bob", side("wall"))], SPOTS,
                poses=[{"person": p, "pose": "stands", "state": f"{p} standing", "fit": "best", "wants": None}
                       for p in ("ann", "ann_young", "bob")])
    seen = look(made)
    assert seen is not None
    assert [(f.sprite, f.pose) for f in seen.figures] == [("ann_young", "ann_young standing"), ("bob", "bob standing")]


@pytest.mark.parametrize(("light", "at"), [(Light.MORNING, (100, 100)), (Light.DAY, (100, 100)), (Light.COLD, (100, 100)),
                                           (Light.DARK, (100, 100)), (Light.DUSK, (100, 100)), (Light.NIGHT, (200, 200))])
def test_people_are_on_their_night_side_only_by_night(light: Light, at: tuple[int, int]) -> None:
    made = town([person("ann", side("fire"), side("bed", "sleeps"))], SPOTS)
    seen = look(made, light=light)
    assert seen is not None and seen.light is light
    assert where(made, light=light) == {"ann": at}


def test_with_no_day_or_night_somebody_is_not_there() -> None:
    made = town([person("ann", side("fire"), {})], SPOTS)
    assert where(made, light=Light.NIGHT) == {}


def test_the_spot_may_be_a_list_read_first_match_first() -> None:
    either = side("fire") | {"spot": [{"when": "seen:x", "spot": "bed"}, {"when": "always", "spot": "wall"}]}
    made = town([person("ann", either)], SPOTS)
    assert (where(made), where(made, seen__x=True)) == ({"ann": (300, 300)}, {"ann": (200, 200)})


def test_somebody_who_is_away_is_not_drawn() -> None:
    made = town([person("ann", side("fire"))], SPOTS, states=["ann_is"])
    assert where(made, state__ann_is="town") == {"ann": (100, 100)}
    assert where(made, state__ann_is="road") == {}
    stays = person("ann", side("fire"), when="ann_is=town")
    assert where(town([stays], SPOTS, states=["ann_is"]), state__ann_is="hurt") == {}, "hurt, and no record of theirs holds"
    made = town([person("ann", side("bed", "lies"), when="ann_is=hurt"), stays], SPOTS, states=["ann_is"])
    assert where(made, state__ann_is="hurt") == {"ann": (200, 200)}, "in bed (1063)"
    assert where(made, state__ann_is="hurt", now=Now(up=(ANN,))) == {"ann": (100, 100)}, "up again, as anybody in town"


@pytest.mark.parametrize(("when", "values", "met", "drawn"), [
    ("ann_is=edge", ("edge", "town"), True, True), ("ann_is=edge", ("edge", "town"), False, False),
    ("always", ("edge", "town"), True, False), ("ann_is!=town", ("edge", "town"), True, False), ("ann_is=edge", ("edge",), True, False)])
def test_somebody_met_at_the_edge_is_drawn_by_a_record_for_that_very_state(when: str, values: tuple[str, ...], met: bool, drawn: bool) -> None:
    made = town([person("ann", side("fire"), when=when)], SPOTS, states=["ann_is"])
    made = replace(made, states={**made.states, StateId("ann_is"): replace(made.states[StateId("ann_is")], values=values)})
    assert where(made, state__ann_is="edge", now=Now(met=(ANN,) if met else ())) == ({"ann": (100, 100)} if drawn else {})


def test_a_spot_in_another_picture_draws_them_there_and_not_in_town() -> None:
    made = town([person("ann", side("gate"))], SPOTS, pages=PAGES, states=["ann_is"])
    assert where(made, state__ann_is="post") == {}
    assert where(made, page="post", seen__built=True, state__ann_is="post") == {"ann": (50, 50)}


def test_a_page_that_has_not_opened_has_no_picture() -> None:
    made = town([], SPOTS, pages=PAGES)
    assert look(made, page="post") is None and look(made, page="nowhere") is None


def test_a_spot_holds_as_many_as_it_says_in_the_sheets_order() -> None:
    made = town([person(n, side("bed")) for n in ("cat", "ann", "bob")], SPOTS)
    assert where(made) == {"cat": (200, 200), "ann": (230, 200)}
    second = spot("bed", 3, (200, 200)) | {"rows": {"of": 2, "step": [0, 28]}}
    made = town([person(n, side("bed")) for n in ("cat", "ann", "bob")], [second])
    assert where(made) == {"cat": (200, 200), "ann": (230, 200), "bob": (200, 228)}


def test_whoever_is_in_the_scene_is_placed_first() -> None:
    made = town([person(n, side("bed")) for n in ("cat", "ann", "bob")], SPOTS)
    assert where(made, scene=["bob"]) == {"bob": (200, 200), "cat": (230, 200)}


def test_two_spots_on_the_same_ground_never_give_one_seat_twice() -> None:
    """A row counted from the other end takes what the first has left."""
    spots = [spot("left", 2, (0, 0), (10, 0)), spot("right", 3, (20, 0), (-10, 0))]
    made = town([person("ann", side("left")), person("bob", side("left")), person("cat", side("right")),
                 person("dan", side("right"))], spots)
    assert where(made) == {"ann": (0, 0), "bob": (10, 0), "cat": (20, 0)}


def test_the_same_save_gives_the_same_picture() -> None:
    made = town([person(n, side("wall")) for n in ("cat", "ann", "bob")], SPOTS)
    assert look(made) == look(made)


def test_a_pose_that_is_unseen_or_has_no_row_draws_nobody() -> None:
    made = town([person("ann", side("fire", "hidden")), person("bob", side("wall", "unwritten"))], SPOTS,
                poses=[{"person": "ann", "pose": "hidden", "state": None, "fit": "unseen", "wants": None}])
    assert where(made) == {}


def borrows(at: dict[str, str], pose: str = "as before") -> Json:
    return side("follows", pose, before=at)


def test_before_reads_that_side_from_the_next_record_down_that_holds() -> None:
    made = town([person("ann", side("fire"), borrows({"spot": "night"}, "sits"), at="i-3"),
                 person("ann", side("fire"), side("wall"), when="seen:x", at="i-2"),
                 person("ann", side("fire"), side("bed"))], SPOTS)
    night = look(made, light=Light.NIGHT)
    assert night is not None and night.figures == (FigureView(ANN, "ann", "is sits", 200, 200, "ann"),), "its own pose"
    assert where(made, light=Light.NIGHT, seen__x=True) == {"ann": (300, 300)}


def test_before_may_take_the_pose_and_the_other_side() -> None:
    made = town([person("ann", borrows({"spot": "night", "pose": "night"}), at="i-2"),
                 person("ann", side("fire"), side("wall", "sleeps"))], SPOTS)
    seen = look(made)
    assert seen is not None and seen.figures == (FigureView(ANN, "ann", "is sleeps", 300, 300, "ann"),)


def test_the_rest_of_the_same_file_comes_before_the_stretches_before() -> None:
    made = town([person("ann", borrows({"spot": "day"}, "stands"), when="seen:x", at="i-2"),
                 person("ann", side("wall"), at="i-2"), person("ann", side("bed"))], SPOTS)
    assert where(made, seen__x=True) == {"ann": (300, 300)}


def test_a_borrowed_side_that_borrows_too_is_looked_on_down() -> None:
    made = town([person("ann", borrows({"spot": "night"}, "stands"), at="i-3"),
                 person("ann", side("fire"), borrows({"spot": "day"}), at="i-2"),
                 person("ann", side("bed"), side("wall"))], SPOTS)
    assert where(made) == {"ann": (200, 200)}


@pytest.mark.parametrize("below", [[], [person("ann", side("fire"), side("wall"), when="seen:never")],
                                    [person("ann", side("fire"), {}), person("ann", side("fire"), side("wall"))]])
def test_with_nothing_below_or_no_such_side_they_are_not_drawn(below: Rows) -> None:
    made = town([person("ann", side("fire"), borrows({"spot": "night"}, "stands"), at="i-2"), *below], SPOTS)
    assert where(made, light=Light.NIGHT) == {}


def test_the_roster_places_somebody_with_no_state_by_the_borrowed_spot() -> None:
    made = town([person("ann", borrows({"spot": "day"}, "stands"), at="i-2"),
                 person("ann", side("wall"), when="seen:x"), person("ann", side("gate"))], SPOTS)
    assert where(made, seen__x=True) == {"ann": (300, 300)}
    assert not _in_town(made) and _in_town(made, seen__x=True)


def _in_town(made: Catalogue, **state: Value) -> bool:
    return bool(first(made.people[ANN], facts(made, **state).holds))
