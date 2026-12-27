"""The checker finds what is wrong with the crews and with the season's bill."""
from __future__ import annotations

import copy
from collections.abc import Callable

import pytest
import sheet_bill as bill
import sheet_check as check
from sheet_model import Record, Sheet, load, shared
from sheets import ROOT

SHEETS = load(ROOT)
AT = [s.id for s in SHEETS].index("i-1")
"""The stretch that the faults are planted in."""
LINES = shared(ROOT, "bill")
WORDS = {line["id"] for line in LINES}


def hearth(sheet: Sheet) -> Record:
    return sheet["crews"][0]


PLANTS: list[tuple[Callable[[Sheet], object], str]] = [
    (lambda s: hearth(s).update(members=["nobody"]), "nobody called nobody"),
    (lambda s: hearth(s).update(lead="nobody"), "nobody called nobody"),
    (lambda s: hearth(s).update(when="gone"), "no state called 'gone'"),
    (lambda s: hearth(s).update(members=[{"person": "lucy", "when": "gone"}]), "no state called 'gone'"),
    (lambda s: hearth(s).update(size="gone"), "no state called 'gone' for its size"),
    (lambda s: s["play"][0].update(crew={"kind": "crew", "of": "gone"}), "no crew called gone"),
    (lambda s: s["play"][0].update(crew={"kind": "state", "of": "gone"}), "no state called 'gone' for its crew"),
]


@pytest.mark.parametrize(("plant", "says"), PLANTS)
def test_a_planted_fault_in_a_crew_is_found(plant: Callable[[Sheet], object], says: str) -> None:
    sheet = copy.deepcopy(SHEETS[AT])
    plant(sheet)
    found = check.problems([sheet])
    assert any(says in p for p in found), found


def test_the_bill_is_sound() -> None:
    assert LINES
    assert bill.problems(SHEETS, ROOT) == []


@pytest.mark.parametrize(("change", "says"), [
    ({"price": ["i-1/r_gone"]}, "no rate, offer or card called i-1/r_gone"),
    ({"back": ["i-1/gone"]}, "no rate, offer or card called i-1/gone"),
    ({"back": "later"}, "nothing comes back by later"),
    ({"joins": "gone"}, "no state called 'gone'"),
    ({"seasons": ["spring"]}, "no season called spring"),
    ({"pays": ["daily"]}, "nothing is paid at daily"),
    ({"sets": {"gone": True}}, "sets gone=True"),
    ({"unpaid": {"holds": ["gone"]}}, "no state called 'gone'"),
    ({"id": "gone"}, "no word for it"),
    ({"after": ["ii-7/no_card"]}, "no rate, offer or card called ii-7/no_card"),
])
def test_a_planted_fault_in_the_bill_is_found(change: Record, says: str) -> None:
    found = bill.check(SHEETS, [LINES[0] | change], WORDS)
    assert any(says in p for p in found), found


def test_a_line_billed_twice_is_found() -> None:
    assert "bill guard_food is declared 2 times" in bill.check(SHEETS, [LINES[0], LINES[0]], WORDS)
