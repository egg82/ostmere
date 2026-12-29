"""Ruling 614: a beat's `seats` that lists two rows sits everybody of its `who` who is there across from each other, for that
scene only, before a spot of anybody's own."""
import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.source import Json
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import PersonId
from ashfall_app.game.drawn import FigureView, Light
from ashfall_app.game.town import drawn
from ashfall_app.game.town.guests import Staged
from tests.economy.towns import facts_of
from tests.town.sheets import STRETCHES, one, person, side, spot, town

TWELVE = tuple("abcdefghijkl")
TABLE = ("back", "front")


def made(*people: tuple[str, Json], holds: int = 13, states: list[str] = []) -> Catalogue:
    spots = [spot("back", holds, (100, 100), (10, 0), "den"), spot("front", holds, (100, 150), (10, 0), "den"),
             spot("bed", 5, (300, 60), where="den"), spot("queue", 9, (400, 200), where="den"), spot("yard", 20, (600, 600)),
             spot("follows", 0, row=None) | {"picture": None, "at": None}]
    return town([*people], spots, pictures=[one("town"), one("den") | {"seats": "queue"}], states=states)


def seen(catalogue: Catalogue, who: tuple[str, ...], seats: str | tuple[str, ...] | None = TABLE, heard: tuple[str, ...] = (),
         facts: dict[Name, Value] | None = None) -> dict[str, FigureView]:
    known = facts_of(catalogue, {**{(Fact.OPENED, s): True for s in STRETCHES}, **(facts or {})})
    picture = drawn(catalogue, known, "den", Light.NIGHT,
                    staged=Staged(tuple(map(PersonId, who)), seats, tuple(map(PersonId, heard))))
    assert picture is not None
    assert len({f.person for f in picture.figures}) == len(picture.figures), "somebody is drawn twice"
    assert len({(f.x, f.y) for f in picture.figures}) == len(picture.figures), "two on one place"
    assert all(0 <= f.x <= picture.width and 0 <= f.y <= picture.height for f in picture.figures)
    return {str(f.person): f for f in picture.figures}


def rows(figures: dict[str, FigureView]) -> tuple[dict[str, int], dict[str, int]]:
    """Who sits in each row, with how many places from its first."""
    back, front = ({p: (f.x - 100) // 10 for p, f in figures.items() if f.y == y} for y in (100, 150))
    return back, front


def outdoors(*names: str) -> list[tuple[str, Json]]:
    return [person(name, side("yard")) for name in names]


def test_the_first_half_sits_from_the_first_place_and_the_rest_back_to_across_from_it() -> None:
    back, front = rows(seen(made(*outdoors(*TWELVE)), TWELVE))
    assert back == {"a": 0, "b": 2, "c": 4, "d": 6, "e": 8, "f": 10}
    assert front == {"g": 10, "h": 8, "i": 6, "j": 4, "k": 2, "l": 0}


def test_with_no_room_for_every_other_place_they_sit_side_by_side() -> None:
    back, front = rows(seen(made(*outdoors(*TWELVE), holds=10), TWELVE))
    assert back == {"a": 0, "b": 1, "c": 2, "d": 3, "e": 4, "f": 5}
    assert front == {"g": 5, "h": 4, "i": 3, "j": 2, "k": 1, "l": 0}


@pytest.mark.parametrize("gone", ["heard", "dead", "no record"])
def test_those_who_are_there_are_halved_and_an_odd_one_goes_to_the_first_half(gone: str) -> None:
    catalogue = made(*outdoors(*(p for p in TWELVE if p != "c" or gone != "no record")), states=["c_is"])
    figures = seen(catalogue, TWELVE, heard=("c",) if gone == "heard" else (),
                   facts={(Fact.STATE, "c_is"): "dead" if gone == "dead" else "here"})
    back, front = rows(figures)
    assert back == {"a": 0, "b": 2, "d": 4, "e": 6, "f": 8, "g": 10}
    assert front == {"h": 8, "i": 6, "j": 4, "k": 2, "l": 0}


def test_a_bed_of_ones_own_is_given_up_for_that_scene_and_kept_in_another() -> None:
    catalogue = made(person("a", side("yard"), side("bed", "sleeps")), *outdoors("b"))
    there, elsewhere = seen(catalogue, ("a", "b")), seen(catalogue, ("a", "b"), None)
    assert rows(there) == ({"a": 0}, {"b": 0})
    assert (elsewhere["a"].x, elsewhere["a"].y, elsewhere["a"].pose) == (300, 60, "is sleeps")
    assert (elsewhere["b"].x, elsewhere["b"].y) == (400, 200)


def test_they_sit_awake_and_the_row_nearer_to_us_has_its_back_to_us() -> None:
    figures = seen(made(person("a", side("yard"), side("bed", "sleeps")), *outdoors("b")), ("a", "b"))
    assert (figures["a"].pose, figures["b"].pose) == ("sitting", "sitting_back")
    figures = seen(made(*outdoors("a", "b")), ("a", "b"), ("front", "back"))
    assert (figures["a"].pose, figures["b"].pose) == ("sitting_back", "sitting")


def test_whoever_isnt_in_the_scene_stays_and_never_shares_a_place() -> None:
    catalogue = made(*outdoors("a", "b"), person("x", None, side("bed", "sleeps")), person("y", None, side("back")))
    figures = seen(catalogue, ("a", "b"))
    assert (figures["x"].x, figures["x"].y, figures["x"].pose) == (300, 60, "is sleeps")
    assert rows(figures) == ({"a": 0, "y": 1}, {"b": 0})


def test_somebody_who_follows_sits_with_the_rest() -> None:
    catalogue = made(person("a", side("bed")), person("b", side("follows", "stands", **{"with": {"person": "a"}})))
    assert rows(seen(catalogue, ("a", "b"))) == ({"a": 0}, {"b": 0})
