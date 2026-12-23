"""Rulings 396 to 398: each person is at their own work, the rest of a full spot stand next to it, and nobody with no `_is` state is lost."""
import pytest

from ashfall_app.design.compile.source import Json
from ashfall_app.design.evaluate import first
from ashfall_app.design.ids import PersonId
from ashfall_app.game.drawn import Light
from ashfall_app.game.town.figures import seated, standing
from tests.town.sheets import facts, person, side, spot, town, where

NOWHERE = {"picture": None, "at": None}
SPOTS = [spot("fire", 3, (100, 100)), spot("wall", 2, (300, 300)), spot("yard", 4, (500, 500)), spot("gate", 2, (50, 50), where="post"),
         spot("follows", 0, row=None) | NOWHERE, spot("work", 0, row=None) | NOWHERE]
PAGES = [{"place": "town", "name": "Town", "opens": "always", "picture": "town"},
         {"place": "post", "name": "Post", "opens": "always", "picture": "post"}]
JOBS = {"dig": "wall", "chop": "yard", "bare": None}
WORKS = side("work", idle="fire")


def follows(who: str) -> Json:
    return side("follows", "stands", **{"with": {"person": who}})


def test_each_person_is_at_the_spot_of_the_card_in_their_own_hands() -> None:
    made = town([person(n, WORKS) for n in ("ann", "bob", "cat", "dan")], SPOTS, jobs=JOBS)
    got = where(made, running={"ann": ("dig",), "bob": ("chop", "dig"), "cat": ("bare",)})
    assert got == {"ann": (300, 300), "bob": (500, 500), "cat": (100, 100), "dan": (130, 100)}


def test_the_rest_at_a_full_spot_stand_next_to_it_and_nobody_at_work_is_left_out() -> None:
    made = town([person(n, WORKS) for n in ("ann", "bob", "cat", "dan")] + [person("eve", follows("cat"))], SPOTS, jobs=JOBS)
    got = where(made, running={n: ("dig",) for n in ("ann", "bob", "cat", "dan")})
    assert got == {"ann": (300, 300), "bob": (330, 300), "cat": (314, 300), "dan": (286, 300), "eve": (328, 300)}


def test_somebody_not_there_by_work_has_no_place_at_a_full_spot() -> None:
    rows = [person(n, side("wall")) for n in ("ann", "bob", "cat")]
    made = town(rows, SPOTS)
    assert where(made) == {"ann": (300, 300), "bob": (330, 300)}
    everyone = standing(dict(made.people), facts(made), "day", [s for s in made.screens if s.kind == "people"],
                        [s for s in made.screens if s.kind == "spots"], [s for s in made.screens if s.kind == "poses"], {})
    assert seated(everyone, "town", (), [s for s in made.screens if s.kind == "spots"]).unseated == (("cat", "wall"),)


def test_one_with_no_state_who_follows_is_where_the_one_they_follow_is() -> None:
    made = town([person("ann", side("fire")), person("bob", follows("ann")), person("cat", side("gate")),
                 person("dan", follows("cat"))], SPOTS, pages=PAGES)
    assert where(made) == {"ann": (100, 100), "bob": (114, 100)}
    assert where(made, page="post") == {"cat": (50, 50), "dan": (64, 50)}


def test_one_idle_has_no_place_at_a_full_spot() -> None:
    made = town([person(n, side("work", idle="wall")) for n in ("ann", "bob", "cat")], SPOTS)
    assert where(made) == {"ann": (300, 300), "bob": (330, 300)}


def test_with_no_state_they_are_drawn_where_a_record_puts_them_though_the_roster_does_not_count_them() -> None:
    made = town([person("ann", None, night=side("fire"))], SPOTS)
    assert not first(made.people[PersonId("ann")], facts(made).holds)
    assert where(made, light=Light.NIGHT) == {"ann": (100, 100)}


@pytest.mark.parametrize(("name", "state"), [("ann", "ann_is"), ("isabella", "pair_at")])
def test_one_whose_own_state_says_away_is_not_drawn_in_the_town(name: str, state: str) -> None:
    made = town([person(name, side("fire"))], SPOTS, states=[state])
    assert where(made, **{f"state__{state}": "road"}) == {}
    assert where(made, **{f"state__{state}": "town"}) == {name: (100, 100)}


def test_at_a_spot_with_too_few_seats_those_not_at_work_there_are_seated_first_after_the_playing_scene() -> None:
    made = town([person("ann", WORKS), person("bob", WORKS), person("cat", side("wall"))], SPOTS, jobs=JOBS)
    working = {n: ("dig",) for n in ("ann", "bob")}
    assert where(made, running=working) == {"cat": (300, 300), "ann": (330, 300), "bob": (314, 300)}
    assert where(made, running=working, scene=("bob",)) == {"bob": (300, 300), "cat": (330, 300), "ann": (314, 300)}
