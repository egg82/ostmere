"""EN10: what `sets` compiles to, what a state's declaration refuses, and one pass over every `sets` in the sheets."""
import json
from collections.abc import Iterator

import pytest
from sheet_model import Run

from ashfall_app.design.cards import AddTo, SetTo
from ashfall_app.design.conditions import Value
from ashfall_app.design.ids import StateId
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.design.sets import applied, read_sets, set_problems
from tests.design.design_sheets import Design, design

FLAG, CHOICE, COUNT = (StateId(n) for n in ("f", "c", "n"))
STATES = {FLAG: StateDef(FLAG, StateKind.FLAG, (), None, None),
          CHOICE: StateDef(CHOICE, StateKind.CHOICE, ("x", "y"), None, None),
          COUNT: StateDef(COUNT, StateKind.COUNT, (), 0, None)}


def test_a_signed_string_adds_and_null_clears():
    assert read_sets({"n": "+2", "f": True, "c": None}) == {COUNT: AddTo(2), FLAG: SetTo(True), CHOICE: SetTo(None)}
    assert read_sets({"n": "-1", "c": "x", "f": "-"}) == {COUNT: AddTo(-1), CHOICE: SetTo("x"), FLAG: SetTo("-")}


@pytest.mark.parametrize(("raw", "problem"), [
    ({"q": True}, "sets q, which isn't declared"),
    ({"f": "+1"}, "adds to f, which is no count"),
    ({"f": "x"}, "sets f=x, which isn't declared"),
    ({"c": "z"}, "sets c=z, which isn't declared"),
    ({"n": True}, "sets n=True, which isn't declared"),
    ({"n": None}, "sets n=None, which isn't declared"),
])
def test_what_a_state_does_not_declare_is_a_problem(raw: dict[str, Value], problem: str):
    assert list(set_problems(read_sets(raw), STATES)) == [problem]


def test_what_is_declared_is_no_problem():
    for raw in ({"f": False, "c": "y", "n": 3}, {"f": None, "c": None, "n": "+1"}):
        assert not list(set_problems(read_sets(raw), STATES))


def test_applied_adds_to_the_value_now():
    now: dict[StateId, Value] = {COUNT: 4}
    assert applied(read_sets({"n": "-1", "c": "x"}), now.get) == {COUNT: 3, CHOICE: "x"}
    assert applied(read_sets({"n": "+1"}), lambda _: None) == {COUNT: 1}


def _sets(record: object) -> Iterator[dict[str, Value]]:
    if isinstance(record, dict):
        for key, value in record.items():
            if key in ("sets", "unpaid_sets") and isinstance(value, dict):
                yield value
            else:
                yield from _sets(value)
    elif isinstance(record, list):
        for value in record:
            yield from _sets(value)


@pytest.fixture(scope="module")
def built() -> Design:
    return design()


def test_every_sets_in_the_sheets_is_declared_and_applies_as_the_reader_does(built: Design):
    found = {json.dumps(raw, sort_keys=True): raw for sheet in built.sheets for raw in _sets([sheet.head, sheet.records])}
    run = Run()
    run.add(built.sheets)
    start = dict(run.states)
    wrong: list[str] = []
    for text, raw in found.items():
        sets = read_sets(raw)
        wrong += [f"{p}: {text}" for p in set_problems(sets, built.states)]
        run.states.update(start)
        given = applied(sets, run.states.get)
        run.put(raw)
        assert {str(k): v for k, v in given.items()} == {k: run.states[k] for k in raw}, text
    assert len(found) > 100 and not wrong, wrong[:10]
