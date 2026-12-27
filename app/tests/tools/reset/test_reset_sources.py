"""What each source of a store's rate is called on the stores screen."""
from __future__ import annotations

import copy

import pytest
import sheet_fields as fields
import sheet_sources as sources
from sheet_model import Record, Sheet, load, shared
from sheets import ROOT

SHEETS = load(ROOT)
AT = [s.id for s in SHEETS].index("i-1")
"""The stretch that the faults are planted in."""
UI = shared(ROOT, "ui-words")
OWN = frozenset(r["phrase"] for r in shared(ROOT / "i-0", "targets") if r["kind"] == "store")
"""The stores that only the opening has."""
UNNAMED = "it changes a store's rate, and nothing says what it is shown as"
NO_PART = "it is no part of a store's rate, so it can't be shown as anything"


def broken(rate: str, change: Record) -> list[Sheet]:
    sheets = [*SHEETS[:AT], copy.deepcopy(SHEETS[AT]), *SHEETS[AT + 1:]]
    record: Record = next(r for r in sheets[AT]["rates"] if r["id"] == rate)
    record.update(change)
    for key in [k for k, v in change.items() if v is None]:
        del record[key]
    return sheets


def test_every_source_has_a_name() -> None:
    assert sources.problems(SHEETS, UI, OWN) == []


@pytest.mark.parametrize("shown", [{"card": "no_such"}, {"person": "no_such"}, {"word": "no_such"}, {"word": "dry_wood"}, {"scene": "camp_fire"}, {},
                                   {"card": "clay_hearth", "person": "lucy"}])
def test_a_name_that_is_nothing_or_two_things_is_found(shown: Record) -> None:
    assert sources.problems(broken("r_hearth", {"shown_as": shown}), UI, OWN) == [f"{SHEETS[AT].id}: rate r_hearth: it can't be shown as {shown}"]


@pytest.mark.parametrize("shown", [{"card": "clay_hearth"}, {"person": "lucy"}])
def test_a_card_or_a_person_can_be_the_name(shown: Record) -> None:
    assert sources.problems(broken("r_hearth", {"shown_as": shown}), UI, OWN) == []


@pytest.mark.parametrize("on", ["store", "need", "yield"])
def test_a_running_rate_of_any_kind_needs_a_name(on: str) -> None:
    acts: Record = next(r for r in SHEETS[AT]["rates"] if r["id"] == "r_hearth")["acts"]
    assert sources.problems(broken("r_hearth", {"acts": acts | {"on": on}, "shown_as": None}), UI, OWN) == [f"{SHEETS[AT].id}: rate r_hearth: {UNNAMED}"]


@pytest.mark.parametrize(("change", "wrong"), [({"on": "cap", "per": None}, True), ({"on": "store", "per": "hour"}, True), ({"on": "store", "per": "once"}, False)])
def test_nothing_runs_on_a_find_and_it_has_no_limit(change: Record, wrong: bool) -> None:
    acts: Record = next(r for r in SHEETS[AT]["rates"] if r["id"] == "r_hearth")["acts"]
    found = sources.problems(broken("r_hearth", {"acts": acts | {"of": "beams"} | change}), UI)
    assert (f"{SHEETS[AT].id}: rate r_hearth: beams is a find, and nothing runs on it" in found) is wrong


def test_a_source_with_no_name_is_found_from_the_sheets_own_check() -> None:
    assert f"{SHEETS[AT].id}: rate r_hearth: {UNNAMED}" in fields.problems(broken("r_hearth", {"shown_as": None}), ROOT)


@pytest.mark.parametrize("change", [{"on": "cap"}, {"per": "once"}, {"of": "hand_hours"}, {"unit": "measures"}, {"op": "times"}])
def test_a_name_on_what_changes_no_stores_rate_is_found(change: Record) -> None:
    acts: Record = next(r for r in SHEETS[AT]["rates"] if r["id"] == "r_hearth")["acts"]
    assert sources.problems(broken("r_hearth", {"acts": acts | change}), UI, OWN) == [f"{SHEETS[AT].id}: rate r_hearth: {NO_PART}"]


def test_a_word_no_rate_uses_is_found() -> None:
    assert sources.problems(SHEETS, [*UI, {"id": "cause_nothing", "kind": "cause"}], OWN) == ["ui-words: no rate is shown as cause_nothing"]


def test_only_a_word_with_a_when_of_its_own_follows_a_causes_first() -> None:
    first = Record({"id": "draught", "kind": "cause", "text": "a"})
    later = Record({**first, "text": "b", "when": "done:x"})
    assert not list(fields.twice([first, later]))
    for rows in ([first, first], [first, Record({**later, "kind": "item"})]):
        assert list(fields.twice(rows)), rows
