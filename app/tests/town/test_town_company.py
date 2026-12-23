"""The spots that are no place of their own (format.md): `follows` beside `with`, `work`, and `instead` on a spot."""
from dataclasses import replace
from typing import Any

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.source import Json
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.game.drawn import Picture
from tests.town.sheets import Rows, look, person, side, spot, thing, town, where

NOWHERE = {"picture": None, "at": None}
SPOTS = [spot("fire", 3, (100, 100)), spot("wall", 4, (300, 300)), spot("yard", 4, (500, 500)), spot("gate", 2, (50, 50), where="post"),
         spot("follows", 0, row=None) | NOWHERE, spot("work", 0, row=None) | NOWHERE]
PAGES = [{"place": "town", "name": "Town", "opens": "always", "picture": "town"},
         {"place": "post", "name": "Post", "opens": "always", "picture": "post"}]


def goes(with_: Json) -> dict[str, Any]:
    return {"with": with_}


def at_home(people: Rows, spots: list[Json], **more: Any) -> Catalogue:
    """Everybody is in town unless a state places them: the roster's own rule is tests/design/test_catalogue_roster.py's."""
    made = town(people, spots, **more)
    return made if "states" in more else replace(made, people={p: (Case(ALWAYS, True),) for p in made.people})


def follows(with_: Json, pose: str = "stands") -> Json:
    return side("follows", pose, **goes(with_))


def things_at(seen: Picture | None) -> dict[str, tuple[int, int]]:
    assert seen is not None
    return {p.piece: (p.x, p.y) for p in seen.pieces}


def test_somebody_who_follows_is_drawn_next_to_that_person() -> None:
    made = at_home([person("ann", side("fire")), person("bob", follows({"person": "ann"}))], SPOTS)
    assert where(made) == {"ann": (100, 100), "bob": (114, 100)}


def test_and_not_at_all_if_that_person_is_not_in_the_picture() -> None:
    made = at_home([person("ann", side("gate")), person("bob", follows({"person": "ann"}))], SPOTS, pages=PAGES)
    assert where(made) == {}
    assert where(made, page="post") == {"ann": (50, 50), "bob": (64, 50)}


def test_those_beside_the_same_one_take_both_sides_and_no_seat() -> None:
    made = at_home([person("ann", side("fire")), *(person(n, follows({"person": "ann"})) for n in ("bob", "cat", "dan")),
                 person("eve", side("fire")), person("fay", side("fire"))], SPOTS)
    assert where(made) == {"ann": (100, 100), "bob": (114, 100), "cat": (86, 100), "dan": (128, 100),
                           "eve": (130, 100), "fay": (160, 100)}


def test_one_who_follows_a_follower_is_next_to_them_and_a_ring_is_nobody() -> None:
    made = at_home([person("ann", side("fire")), person("bob", follows({"person": "ann"})), person("cat", follows({"person": "bob"})),
                 person("dan", follows({"person": "eve"})), person("eve", follows({"person": "dan"}))], SPOTS)
    assert where(made) == {"ann": (100, 100), "bob": (114, 100), "cat": (128, 100)}


def test_a_follower_who_is_away_is_not_drawn() -> None:
    made = at_home([person("ann", side("fire")), person("bob", follows({"person": "ann"}))], SPOTS, states=["ann_is", "bob_is"])
    assert where(made, state__ann_is="town", state__bob_is="road") == {"ann": (100, 100)}


def test_somebody_is_drawn_next_to_a_thing_while_it_shows() -> None:
    made = at_home([person("ann", follows({"piece": "stone"}))], SPOTS, scene=[thing("stone", "wall", when="seen:x")])
    assert where(made) == {}
    assert where(made, seen__x=True) == {"ann": (314, 300)}


def test_somebody_is_drawn_next_to_a_cards_spot() -> None:
    made = at_home([person("ann", follows({"card": "dig"})), person("bob", follows({"card": "haul"}))], SPOTS,
                jobs={"dig": "wall", "haul": None})
    assert where(made) == {"ann": (314, 300)}


def test_a_thing_may_follow_a_person_or_another_thing() -> None:
    scene = [thing("lens", "follows", **goes({"person": "ann"})), thing("stone", "wall"),
             thing("cord", "follows", **goes({"piece": "stone"}))]
    made = at_home([person("ann", side("fire"))], SPOTS, scene=scene)
    assert things_at(look(made)) == {"lens": (114, 100), "stone": (300, 300), "cord": (314, 300)}
    assert things_at(look(at_home([], SPOTS, scene=scene[1:]))) == {"stone": (300, 300), "cord": (314, 300)}


def test_a_thing_that_follows_somebody_who_is_not_there_is_not_drawn() -> None:
    made = at_home([person("ann", side("gate"))], SPOTS, scene=[thing("lens", "follows", **goes({"person": "ann"}))])
    assert things_at(look(made)) == {}


JOBS = {"old": "wall", "new": "yard", "bare": None}
WORKS = side("work", idle="fire")


@pytest.mark.parametrize(("running", "at"), [(("old",), (300, 300)), (("old", "new"), (500, 500)), (("new", "old"), (500, 500)),
                                              (("old", "bare"), (300, 300)), ((), (100, 100)), (("bare",), (100, 100))])
def test_work_is_the_spot_of_the_newest_card_in_hand_that_has_one(running: tuple[str, ...], at: tuple[int, int]) -> None:
    made = at_home([person("ann", WORKS)], SPOTS, jobs=JOBS)
    assert where(made, running={"ann": running}) == {"ann": at}


def test_with_no_card_running_and_no_idle_nobody_is_drawn() -> None:
    made = at_home([person("ann", side("work"))], SPOTS, jobs=JOBS)
    assert where(made) == {} and where(made, running={"ann": ("old",)}) == {"ann": (300, 300)}


def test_a_thing_at_work_is_at_the_running_cards_spot() -> None:
    made = at_home([], SPOTS, scene=[thing("pot", "work", idle="fire")], jobs=JOBS)
    assert things_at(look(made)) == {"pot": (100, 100)}
    assert things_at(look(made, running={"ann": ("new",), "bob": ("old",)})) == {"pot": (500, 500)}


BEFORE_SPOTS = [person("ann", {"at": "", "pose": "stands", "spot": "follows", "before": {"spot": "day"}}, when="seen:x", at="i-2"),
                person("ann", follows({"person": "bob"})), person("bob", side("fire"))]


def test_a_side_read_from_the_record_below_brings_its_with() -> None:
    assert where(at_home(BEFORE_SPOTS, SPOTS), seen__x=True) == {"bob": (100, 100), "ann": (114, 100)}


def moving(name: str, holds: int, at: tuple[int, int], *cases: tuple[str, str]) -> Json:
    return spot(name, holds, at) | {"instead": [{"when": when, "spot": to} for when, to in cases]}


MOVING = [moving("fire", 3, (100, 100), ("seen:x", "wall"), ("seen:y", "yard")), moving("wall", 4, (300, 300), ("seen:z", "yard")),
          spot("yard", 4, (500, 500)), *SPOTS[3:]]


@pytest.mark.parametrize(("seen", "at"), [((), (100, 100)), (("x",), (300, 300)), (("y",), (500, 500)), (("x", "y"), (300, 300)),
                                          (("x", "z"), (500, 500)), (("z",), (100, 100))])
def test_instead_sends_people_on_by_the_new_spots_own_too(seen: tuple[str, ...], at: tuple[int, int]) -> None:
    made = at_home([person("ann", side("fire"))], MOVING)
    assert where(made, **{f"seen__{name}": True for name in seen}) == {"ann": at}


def test_instead_moves_people_and_leaves_things() -> None:
    rows: Rows = [person("ann", side("work", idle="fire")), person("bob", follows({"card": "dig"}))]
    made = at_home(rows, MOVING, scene=[thing("pot", "fire"), thing("cup", "follows", **goes({"card": "dig"}))], jobs={"dig": "fire"})
    assert where(made, seen__x=True) == {"ann": (300, 300), "bob": (314, 300)}
    assert things_at(look(made, seen__x=True)) == {"pot": (100, 100), "cup": (114, 100)}
