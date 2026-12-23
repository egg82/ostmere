"""How much of a picture shows (ruling 526): the first of its `views` that holds, from the top left corner of its ground."""
from typing import Any

import pytest

from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.town.now import Now
from tests.design.design_sheets import compiled
from tests.town.sheets import look, one, person, side, spot, thing, town

VIEWS = [{"when": "far", "size": [960, 832]}, {"when": "near", "size": [576, 352]}, {"when": "always", "size": [480, 288]}]


def street():
    return town(people=[person("ann", side("well"), side("well")), person("bob", side("gate"), side("gate")),
                        person("cat", side("low"), side("low")), person("dan", side("lower"), side("lower"))],
                spots=[spot("well", 1, (100, 200)), spot("gate", 1, (500, 300)), spot("low", 1, (200, 316)), spot("lower", 1, (200, 317)), spot("yard", 1, (900, 800))],
                scene=[thing("tent", "well"), thing("arch", "gate"), thing("barn", "yard")],
                states=["far", "near"], pictures=[one("town") | {"views": VIEWS}], jobs={"build": "yard"})


@pytest.mark.parametrize(("state", "size", "people", "pieces"), [
    ({}, (480, 288), ["ann", "cat"], ["tent"]),
    ({"state__near": True}, (576, 352), ["ann", "bob", "cat", "dan"], ["tent", "arch"]),
    ({"state__near": True, "state__far": True}, (960, 832), ["ann", "bob", "cat", "dan"], ["tent", "arch", "barn"])])
def test_the_first_view_that_holds_is_the_size_and_nothing_outside_it_is_drawn(state: dict[str, Any], size: tuple[int, int], people: list[str], pieces: list[str]):
    seen = look(street(), **state)
    assert seen is not None
    assert (seen.width, seen.height) == size
    assert [str(f.person) for f in seen.figures] == people
    assert sorted(p.piece for p in seen.pieces) == sorted(pieces)


def test_it_never_looks_at_a_build_outside_it():
    now = Now(built=(CardId("build"),))
    small, whole = look(street(), now=now), look(street(), now=now, state__far=True)
    assert small is not None and whole is not None and whole.focus is not None
    assert small.focus is None
    assert (whole.focus.x, whole.focus.y) == (900, 800)


def test_the_real_town_begins_at_its_smallest_view():
    seen = look(compiled())
    assert seen is not None
    assert (seen.width, seen.height) == (480, 288)
