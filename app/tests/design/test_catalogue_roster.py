"""Who is in town: a person's own state decides, and only somebody with none is placed by their record's spot by day."""
import json
from functools import cache

import pytest
from test_compile_sheets import files

from ashfall_app.design.compile.page import Pages
from ashfall_app.design.compile.source import Row, Source, read
from ashfall_app.design.conditions import Name
from ashfall_app.design.effect_sheets import by_kind, known
from ashfall_app.design.evaluate import first, holds
from ashfall_app.design.ids import PersonId
from ashfall_app.design.targets import Targets


@cache
def real() -> dict[str, list[Row]]:
    return read(files())


def in_town(people: str, states: str, state: dict[str, str]) -> bool | None:
    rows = real() | {"people": [("i-1", json.loads(people))]}
    if states:
        rows["states"] = [*rows["states"], ("i-1", json.loads(states))]
    roster = Pages(Source(rows, Targets((), known(by_kind({}))))).roster()

    def value(name: Name) -> str | bool | None:
        return state.get(name[1], name[0].value in ("seen", "opened"))

    return first(roster[PersonId("somebody")], lambda when: holds(when, value))


def record(day: str) -> str:
    return '{"person": "somebody", "when": "always", "day": %s, "night": null, "job": "", "sprite": ""}\n' % day


IS = '\n{"id": "somebody_is", "kind": "choice", "values": ["town", "road"], "about": ""}\n'


@pytest.mark.parametrize(("spot", "there"), [("ruin", True), ("hall_bench_back", True), ("clay_bank", True), ("slope_near", True),
                                              ("flats_bank", True), ("post_fire", True), ("follows", True), ("work", True)])
def test_with_no_state_one_record_that_holds_counts_them_in(spot: str, there: bool) -> None:
    """Ruling 397."""
    assert in_town(record('{"pose": "", "spot": "%s"}' % spot), "", {}) is there


def test_with_no_state_and_no_record_that_holds_they_are_not_in() -> None:
    row = record('{"pose": "", "spot": "ruin"}').replace('"always"', '"somebody_is=road"')
    assert not in_town(row, "", {})
    assert in_town(row, "", {"somebody_is": "road"}) is True


def test_a_state_decides_over_the_spot() -> None:
    assert in_town(record('{"pose": "", "spot": "ruin"}'), IS, {"somebody_is": "town"}) is True
    assert not in_town(record('{"pose": "", "spot": "ruin"}'), IS, {"somebody_is": "road"})
