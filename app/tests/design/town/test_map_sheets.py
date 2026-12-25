"""What maps.jsonl cites is there, and each thing on a sheet has one place on it (SC34)."""
from dataclasses import replace
from typing import Any

import pytest

from ashfall_app.design.compile.census import census
from ashfall_app.design.compile.checks_names import names
from ashfall_app.design.compile.maps import maps_of
from ashfall_app.design.compile.source import Source
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Join, Not
from ashfall_app.design.parts.maps import MapSheet, RimEnd, Shape
from ashfall_app.design.effect_sheets import known
from ashfall_app.design.targets import Targets
from tests.story import small

HERE = {"place": "mill", "at": [10, 20]}
SHEET: dict[str, Any] = {"id": "near", "title": "map_near", "when": "always", "drawn": "ink", "shows": "a hill", "marks": [HERE],
                         "names": [], "ground": [], "why": "one"}
WORD = {"id": "map_near", "kind": "heading", "text": "Near"}


def compiled(**fields: Any) -> tuple[tuple[MapSheet, ...], list[str]]:
    rows = {"stretch": [], "states": [], "ui-words": [("", WORD)], "pages": [("", {"place": "mill"})], "maps": [("", SHEET | fields)]}
    src = Source(rows, Targets((), known({})))
    return maps_of(src), [*census({"maps": rows["maps"]}), *src.problems]


def test_a_place_may_change_and_end() -> None:
    cases = [{"when": "seen:a", "line": [[0, 0], [5, 5]]}, {"when": "always", "line": [[0, 0], [9, 9], [960, 832]]}]
    (sheet,), problems = compiled(marks=[HERE | {"until": "seen:b"}], ground=[
        {"id": "road", "what": "a road", "when": "seen:a", "until": "seen:b", "line": cases}, {"id": "hill", "what": "a hill", "box": [1, 2, 3, 4]}])
    a, b = Atom(Fact.SEEN, "a"), Atom(Fact.SEEN, "b")
    road, hill = sheet.ground
    assert not problems and sheet.title == "heading:map_near" and sheet.marks[0].when == Not(b)
    assert (road.when, road.shape) == (Join(True, (a, Not(b))), Shape.LINE)
    assert road.points == (Case(a, ((0, 0), (5, 5))), Case(ALWAYS, ((0, 0), (9, 9), (960, 832))))
    assert (hill.when, hill.shape, hill.points) == (ALWAYS, Shape.BOX, (Case(ALWAYS, ((1, 2), (3, 4))),))


@pytest.mark.parametrize(("fields", "fault"), [
    ({"title": "map_gone"}, "map_gone names 0 words"),
    ({"names": [{"text": "map_gone", "at": [1, 1], "when": "always"}]}, "map_gone names 0 words"),
    ({"marks": [{"place": "gone", "at": [1, 1]}]}, "no page called gone"),
    ({"marks": [{"place": "mill", "at": [961, 1]}]}, "961, 1 is off the sheet"),
    ({"marks": [{"place": "mill", "at": [{"when": "seen:a", "at": [1, 1]}]}]}, "no at that always holds"),
    ({"ground": [{"id": "x", "what": "x", "when": "always"}]}, "x needs one of at, line and box"),
    ({"ground": [{"id": "x", "what": "x", "when": "always", "at": [1, 1], "box": [1, 1, 2, 2]}]}, "x needs one of at, line and box"),
    ({"rim": [{"id": "x", "when": "always", "at": [1, 1], "line": [[1, 1], [2, 2]]}]}, "x needs one of at and line"),
    ({"rim": [{"id": "x", "when": "always", "at": [1, 1], "to": "the_end"}]}, "'the_end' is not a valid RimEnd"),
    ({"rim": [{"id": "x", "when": "always", "line": [[1, 1], [2, 2]], "to": "lamp_reached"}]}, "x stops at a lamp"),
    ({"marks": [HERE | {"colour": "red"}]}, "marks[].colour is neither carried nor dropped"),
])
def test_a_sheet_with_a_fault_doesnt_compile(fields: dict[str, Any], fault: str) -> None:
    _, problems = compiled(**fields)
    assert len(problems) == 1 and fault in problems[0], problems


def test_the_cairns_and_the_rim_are_carried() -> None:
    (sheet,), problems = compiled(rim_from="seen:a", rim_dunes="seen:c", lamps={"when": "seen:b", "line": [[1, 1], [2, 2]]}, rim=[
        {"id": "home", "when": "always", "at": [5, 5]}, {"id": "road", "when": "seen:a", "line": [[1, 1], [2, 2], [9, 9]], "to": "lamp_reached"}])
    a, b = Atom(Fact.SEEN, "a"), Atom(Fact.SEEN, "b")
    home, road = sheet.rim
    assert not problems and sheet.rim_from == a and sheet.rim_dunes == Atom(Fact.SEEN, "c") and sheet.lamps is not None
    assert (sheet.lamps.when, sheet.lamps.line) == (b, ((1, 1), (2, 2)))
    assert (home.shape, home.to, road.shape, road.to, road.when) == (Shape.AT, None, Shape.LINE, RimEnd.LAMP_REACHED, a)


def test_a_condition_on_a_sheet_names_what_is_there() -> None:
    maps, problems = compiled(ground=[{"id": "x", "what": "x", "at": [{"when": "seen:gone", "at": [1, 1]}, {"when": "always", "at": [2, 2]}]}])
    assert not problems
    made = small.catalogue()
    assert set(names(replace(made, maps=maps))) - set(names(made)) == {"maps/near: reads seen:gone, which isn't there"}
