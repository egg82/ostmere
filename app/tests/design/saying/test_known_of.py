"""What is known of a person is written in the lines files, under `person:<id>` (format.md, Lines)."""
from dataclasses import replace
from typing import Any

import pytest

from ashfall_app.design.compile.checks import known_of
from ashfall_app.design.compile.source import Source, read
from ashfall_app.design.compile.story import Lines
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact
from ashfall_app.design.ids import PLAYER, PersonId
from ashfall_app.design.records import Line
from ashfall_app.design.effect_sheets import known
from ashfall_app.design.targets import Targets
from tests.story.small import catalogue, line, sets, state

FILES = {"i-1/stretch.json": '{"id": "i-1", "opens": "always", "ends": "never"}'}
ROW: dict[str, Any] = {"id": "ann.1", "in": "person:ann", "seq": 1, "who": "telling", "when": "o_ask=yes", "text": "She mends nets."}


def test_a_line_of_what_is_known_waits_for_its_stretch_and_stays_known_after_it() -> None:
    src = Source({**read(FILES), "states": [("i-1", {"id": "o_ask", "kind": "choice"})]}, Targets(iter(()), known({})))
    src.over["i-1"] = Atom(Fact.STATE, "over")
    made = Lines(src, {}, {}).line("i-1", ROW)
    assert (made.where, made.text) == ("person:ann", "She mends nets.")
    assert Atom(Fact.OPENED, "i-1") in getattr(made.when, "parts", ()) and src.over["i-1"] not in getattr(made.when, "parts", ())


@pytest.mark.parametrize(("bad", "about"), [
    (line("a", "person:nobody"), "person:nobody"), (line("a", "person:player"), "person:player"), (line("a", "person:ann", who="ann"), "a"),
    (line("a", "person:ann", sets=sets(told=True)), "a")])
def test_one_that_no_page_could_say_is_refused(bad: Line, about: str) -> None:
    made = replace(catalogue(states=(state("told"),), lines=(bad,)), people={p: (Case(ALWAYS, True),) for p in (PLAYER, PersonId("ann"))})
    assert [fault.split(": ")[0] for fault in known_of(made)] == [about]


def test_versions_and_things_known_pass() -> None:
    lines = (line("a", "person:ann", 1), line("b", "person:ann", 1), line("c", "person:ann", 2))
    assert not list(known_of(replace(catalogue(lines=lines), people={PersonId("ann"): (Case(ALWAYS, True),)})))
