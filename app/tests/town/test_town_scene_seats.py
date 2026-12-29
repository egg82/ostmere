"""Ruling 565: whoever of a scene's `who` has no spot of their own in its picture stands at the picture's `seats` (the beat's
own goes first), and in the town next to somebody. Only in that scene's picture."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.source import Json
from ashfall_app.design.conditions import ALWAYS, Case, Fact, Name, Value
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import PLAYER, PersonId
from ashfall_app.game.drawn import Light
from ashfall_app.game.town import drawn
from ashfall_app.game.town.guests import Staged
from tests.economy.towns import facts_of
from tests.town.sheets import STRETCHES, one, person, side, spot, town, where

SPOTS = [spot("fire", 2, (100, 100), where="den"), spot("mouth", 5, (300, 300), where="den"), spot("bank", 5, (500, 500), where="den"),
         spot("yard", 4, (600, 600)), spot("follows", 0, row=None) | {"picture": None, "at": None}]
PICTURES = [one("town"), one("den") | {"seats": "mouth"}]


def made(*people: tuple[str, Json], states: list[str] = [], pages: list[Json] | None = None) -> Catalogue:
    return town([*people], SPOTS, pictures=PICTURES, states=states, pages=pages)


def shown(catalogue: Catalogue, name: str, *who: str, seats: str | None = None, facts: dict[Name, Value] | None = None) -> dict[str, tuple[int, int]]:
    known: KeptFacts = facts_of(catalogue, {**{(Fact.OPENED, s): True for s in STRETCHES}, **(facts or {})})
    seen = drawn(catalogue, known, name, Light.DAY, staged=Staged(tuple(PersonId(p) for p in who), seats))
    assert seen is not None
    return {f.person: (f.x, f.y) for f in seen.figures}


ANN, BOB, CAT = person("ann", side("yard")), person("bob", side("yard")), person("cat", side("mouth"))


def test_those_with_no_spot_stand_at_the_pictures_seats_in_the_order_of_who_after_whoever_is_there() -> None:
    catalogue = made(ANN, BOB, CAT)
    assert shown(catalogue, "den", "bob", "ann", "cat") == {"cat": (300, 300), "bob": (330, 300), "ann": (360, 300)}


def test_a_beats_own_seats_go_first_and_its_pose_is_their_own() -> None:
    catalogue = made(person("ann", side("yard", "sits")))
    seen = drawn(catalogue, facts_of(catalogue, {(Fact.OPENED, s): True for s in STRETCHES}), "den", Light.DAY,
                 staged=Staged((PersonId("ann"),), "bank"))
    assert seen is not None
    assert [(f.person, f.pose, f.x, f.y) for f in seen.figures] == [("ann", "is sits", 500, 500)]


def test_at_night_somebody_stood_there_is_awake() -> None:
    catalogue = made(person("ann", side("yard", "sits"), side("yard", "sleeps")))
    seen = drawn(catalogue, facts_of(catalogue, {(Fact.OPENED, s): True for s in STRETCHES}), "den", Light.NIGHT,
                 staged=Staged((PersonId("ann"),)))
    assert seen is not None and [f.pose for f in seen.figures] == ["is sits"]


def test_a_scene_draws_nobody_asleep_but_the_hurt() -> None:
    """The player is at their day's spot and the others at the seats, not at their beds. With no scene on, a sleeper sleeps."""
    poses = [{"person": who, "pose": "sleeps", "state": "asleep", "fit": "best", "wants": None} for who in (PLAYER, "ann", "bob", "cat")]
    catalogue = town([person("ann", side("fire", "sleeps")), person("bob", side("yard", "sleeps")), person("cat", side("fire", "sleeps"))],
                     SPOTS, pictures=PICTURES, poses=poses, states=["cat_is"], pages=[{"place": "den", "name": "Den", "opens": "always", "picture": "den"}])
    known = facts_of(catalogue, {**{(Fact.OPENED, s): True for s in STRETCHES}, (Fact.STATE, "cat_is"): "hurt"})
    seen = drawn(catalogue, known, "den", Light.DAY, staged=Staged(tuple(map(PersonId, ("ann", "bob", "cat")))))
    assert seen is not None and {f.person: f.pose for f in seen.figures} == {"ann": "standing", "bob": "standing", "cat": "asleep"}
    quiet = drawn(catalogue, known, "den", Light.DAY)
    assert quiet is not None and [f.pose for f in quiet.figures] == ["asleep", "asleep"]
    mine = town([person(PLAYER, side("bank"), side("fire", "sleeps")), person("ann", side("yard"), side("fire", "sleeps"))], SPOTS, pictures=PICTURES, poses=poses[:2] + [{"person": who, "pose": "stands", "state": "standing", "fit": "best", "wants": None} for who in (PLAYER, "ann")])
    seen = drawn(mine, facts_of(mine, {(Fact.OPENED, s): True for s in STRETCHES}), "den", Light.NIGHT, staged=Staged((PLAYER, PersonId("ann"))))
    assert seen is not None and {f.person: (f.x, f.y) for f in seen.figures} == {PLAYER: (500, 500), "ann": (300, 300)}


def test_somebody_with_a_spot_of_their_own_keeps_it_and_follows_counts_as_one() -> None:
    catalogue = made(person("ann", side("fire")), person("bob", side("follows", "stands", **{"with": {"person": "ann"}})))
    assert shown(catalogue, "den", "ann", "bob") == {"ann": (100, 100), "bob": (114, 100)}


def test_with_no_seat_left_at_their_own_spot_they_stand_at_the_pictures_seats() -> None:
    catalogue = made(person("ann", side("fire")), person("bob", side("fire")), person("cat", side("fire")))
    assert shown(catalogue, "den", "ann", "bob", "cat") == {"ann": (100, 100), "bob": (130, 100), "cat": (300, 300)}


def test_the_dead_are_not_drawn() -> None:
    catalogue = made(ANN, BOB, states=["ann_is"])
    assert shown(catalogue, "den", "ann", "bob", facts={(Fact.STATE, "ann_is"): "dead"}) == {"bob": (300, 300)}


def test_in_the_town_they_stand_next_to_the_player() -> None:
    catalogue = made(person(PLAYER, side("yard")), person("ann", side("fire")))
    assert shown(catalogue, "town", "ann", PLAYER) == {PLAYER: (600, 600), "ann": (614, 600)}


def test_and_with_the_player_away_next_to_the_first_of_who_who_has_a_spot_though_their_state_says_away() -> None:
    catalogue = made(person(PLAYER, side("yard")), person("ann", side("fire")), person("bob", side("yard")), person("cat", side("yard")),
                     states=["player_is", "cat_is"])
    away = {p: (Case(ALWAYS, p not in (PLAYER, "cat")),) for p in catalogue.people}
    assert shown(replace(catalogue, people=away), "town", "cat", "bob", "ann") == {"bob": (600, 600), "cat": (614, 600), "ann": (586, 600)}


def test_nobody_in_the_town_has_a_spot_and_nobody_is_drawn() -> None:
    catalogue = made(person("ann", side("fire")))
    assert shown(catalogue, "town", "ann") == {}


def test_the_places_own_page_does_not_change() -> None:
    catalogue = made(ANN, CAT, pages=[{"place": "den", "name": "Den", "opens": "always", "picture": "den"}])
    assert where(catalogue, page="den") == {"cat": (300, 300)}


@pytest.mark.parametrize(("who", "heard", "drawn_there"), [
    ("ann bob", "bob", {"ann", "cat"}),  # given no seat
    ("ann cat", "cat", {"ann"}),  # nor drawn at a spot of their own
])
def test_whom_a_scene_only_hears_is_not_drawn_in_its_picture(who: str, heard: str, drawn_there: set[str]) -> None:
    catalogue = made(ANN, BOB, CAT)
    staged = Staged(tuple(PersonId(p) for p in who.split()), heard=(PersonId(heard),))
    seen = drawn(catalogue, facts_of(catalogue, {(Fact.OPENED, s): True for s in STRETCHES}), "den", Light.DAY, staged=staged)
    assert seen is not None and {f.person for f in seen.figures} == drawn_there


def test_nor_at_their_spot_where_the_scene_is_told_over_the_town() -> None:
    catalogue = made(ANN, BOB)
    seen = drawn(catalogue, facts_of(catalogue, {(Fact.OPENED, s): True for s in STRETCHES}), "town", Light.DAY,
                 staged=Staged((PersonId("ann"), PersonId("bob")), heard=(PersonId("bob"),)))
    assert seen is not None and [f.person for f in seen.figures] == ["ann"]
