"""How much of a picture shows (ruling 526): the first of its `views` that holds, from the top left corner of its ground."""
from typing import Any

import pytest

from ashfall_app.design.conditions import Atom, Condition, Fact, Join
from ashfall_app.design.evaluate import first
from ashfall_app.design.sides import listed, point, words
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.drawn import Light
from ashfall_app.game.town.now import Now
from ashfall_app.game.town.pieces import drawn_as
from tests.design.design_sheets import compiled
from tests.town import sheets
from tests.town.sheets import facts, look, one, person, shows, side, spot, thing, town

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


def test_a_thing_is_judged_by_the_place_it_stands_at_and_not_by_where_its_drawing_ends():
    made = town(spots=[spot("fire", 1, (270, 215)), spot("hill", 1, (270, 400))], scene=[thing("light", "fire"), thing("beam", "hill")],
                scenes=[shows("i-1/light", "warm") | {"foot": [272, 349]}, shows("i-1/beam", "warm") | {"foot": [270, 200]}],
                pictures=[one("town") | {"views": VIEWS}])
    seen = look(made)
    assert seen is not None
    assert [(p.piece, p.x, p.y) for p in seen.pieces] == [("light", 272, 349)]


def wanted(when: Condition) -> list[Atom]:
    """What has to be so for it to hold. The rest of it asks for what isn't."""
    return [when] if isinstance(when, Atom) else [a for part in when.parts for a in wanted(part)] if isinstance(when, Join) else []


def test_all_of_the_openings_things_that_stand_in_its_first_view_are_drawn_there(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(sheets, "STRETCHES", ("i-0",))
    made = compiled()
    at = {s.id: point(s.fields["at"]) for s in made.screens if s.kind == "spots" and s.fields["picture"] == "town"}
    rows = [s for s in made.screens if s.kind == "scenes"]
    drawn, missing = 0, list[str]()
    for record in drawn_as([s for s in made.screens if s.kind == "scene" and s.stretch == "i-0"], rows):
        state: dict[str, Any] = {f"{atom.fact.value}__{atom.name}": 9 if atom.fact is Fact.STAGE else True for atom in wanted(record.when)}
        known = facts(made, **state)
        assert known.holds(record.when), record.id
        x, y = at[first(words(record.fields["spot"]), known.holds) or ""]
        if not (x <= 480 and y <= 288):
            continue
        both = [look(made, light=light, **state) for light in (Light.DAY, Light.NIGHT)]
        assert all(seen is not None and (seen.width, seen.height) == (480, 288) for seen in both)
        drawn += 1
        if not any(p.piece in (listed(record.fields["piece"]) or (record.fields["piece"],)) for seen in both if seen for p in seen.pieces):
            missing.append(record.id)
    assert drawn > 5
    assert missing == []
