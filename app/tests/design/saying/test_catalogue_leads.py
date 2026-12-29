"""Where goals and what is waiting lead (format.md, `leads`), over the real sheets."""
from typing import Any

import pytest
from design_sheets import compiled
from test_catalogue_fidelity import raw

from ashfall_app.design.parts.tap import Lead, LeadTo
from ashfall_app.design.records import Line, Slot


def _lines() -> dict[str, Line]:
    return {line.id: line for group in compiled().lines.values() for line in group}


@pytest.fixture(scope="module")
def sheets() -> tuple[dict[str, Line], list[dict[str, Any]]]:
    """The compiled lines, and the rows as written that say where they lead."""
    return _lines(), [r for _, r in raw()["lines"] if "leads" in r]


def test_what_a_line_writes_wins_and_null_is_nowhere(sheets: tuple[dict[str, Line], list[dict[str, Any]]]) -> None:
    got, written = sheets
    assert written and any(r["leads"] is None for r in written)
    for r in written:
        want = None if r["leads"] is None else Lead(*[(LeadTo(k), (v,) if isinstance(v, str) else tuple(v)) for k, v in r["leads"].items()][0])
        assert got[r["id"]].leads == want, r["id"]


def test_every_lead_names_something_and_no_other_line_has_one() -> None:
    made = compiled()
    there = {LeadTo.CARD: set(made.cards), LeadTo.OFFER: set(made.questions)}
    led = [line for line in _lines().values() if line.leads is not None]
    assert {line.leads.to for line in led if line.leads} >= {LeadTo.CARD, LeadTo.OFFER}
    assert all(line.where in (Slot.GOAL, Slot.RETURN) for line in led)
    assert not [line.id for line in led if line.leads and line.leads.to in there and not set(line.leads.ids) <= set(there[line.leads.to])]
