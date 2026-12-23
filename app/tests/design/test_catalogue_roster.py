"""Who is in town: a person's own state decides, and only somebody with none is placed by their record's spot by day."""
import json
from functools import cache

import pytest
from test_compile_sheets import compiled, files

from ashfall_app.design.compile.page import Pages
from ashfall_app.design.compile.source import Row, Source, read
from ashfall_app.design.conditions import Name
from ashfall_app.design.effect_sheets import by_kind, known
from ashfall_app.design.effects import SceneTarget
from ashfall_app.design.evaluate import first, holds
from ashfall_app.design.ids import PersonId
from ashfall_app.design.targets import Targets


pytestmark = pytest.mark.usefixtures("sheets_compiled")


@cache
def real() -> dict[str, list[Row]]:
    return read(files())


def in_town(people: str, states: str, state: dict[str, str]) -> bool | None:
    rows = real() | {"people": [("i-1", json.loads(people))]}
    if states:
        rows["states"] = [*rows["states"], ("i-1", json.loads(states))]
    roster = Pages(Source(rows, Targets((), known(by_kind({}))))).roster()

    def value(name: Name) -> str | bool | None:
        return state.get(name[1], name[0].value == "seen")

    return first(roster[PersonId("somebody")], lambda when: holds(when, value))


def record(day: str) -> str:
    return '{"person": "somebody", "when": "always", "day": %s, "night": null, "job": "", "sprite": ""}\n' % day


IS = '\n{"id": "somebody_is", "kind": "choice", "values": ["town", "road"], "about": ""}\n'


@pytest.mark.parametrize(("spot", "there"), [("ruin", True), ("hall_bench_back", True), ("post_fire", False), ("follows", False)])
def test_with_no_state_the_spot_decides(spot: str, there: bool) -> None:
    assert in_town(record('{"pose": "", "spot": "%s"}' % spot), "", {}) is there


def test_a_state_decides_over_the_spot() -> None:
    assert in_town(record('{"pose": "", "spot": "ruin"}'), IS, {"somebody_is": "town"}) is True
    assert not in_town(record('{"pose": "", "spot": "ruin"}'), IS, {"somebody_is": "road"})


def test_the_later_spot_of_a_list_is_read_when_the_first_does_not_hold() -> None:
    spots = '[{"when": "somebody_is=road", "spot": "ruin"}, {"when": "always", "spot": "post_fire"}]'
    assert in_town(record('{"pose": "", "spot": %s}' % spots), "", {"somebody_is": "road"}) is True
    assert in_town(record('{"pose": "", "spot": %s}' % spots), "", {}) is False


def test_every_scene_an_effect_counts_is_a_scene() -> None:
    made, _ = compiled()
    named = [t.beat for e in made.effects.values() for t in (*e.reaches, *e.within, *e.each) if isinstance(t, SceneTarget)]
    assert named and set(named) <= set(made.beats)
