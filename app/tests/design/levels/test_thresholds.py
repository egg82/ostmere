"""The levels that set a state, compiled over the real sheets, and red on planted faults."""
import json
from fractions import Fraction
from functools import cache
from typing import Any

import pytest
from test_compile_sheets import raw
from tests.design.design_sheets import files

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.build import compile_found
from ashfall_app.design.ids import StateId
from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.economy.measures import check
from tests.economy.small import begun, counted
from tests.economy.test_split_spans import FACTS
from tests.economy.towns import holding

type Row = dict[str, Any]
CASES: tuple[tuple[Row, Level], ...] = (
    ({"state": "t_cold", "measures": "need", "of": "warmth", "set": "at_most", "level": 3, "ends": 5},
     Level(Measures.NEED, "warmth", True, Fraction(3), Fraction(5))),
    ({"state": "t_wood", "measures": "store", "of": "dry_wood", "set": "at_least", "level": 15, "ends": None},
     Level(Measures.STORE, "dry_wood", False, Fraction(15), None)),
    ({"state": "t_low", "measures": "store", "of": "roots", "set": "at_most", "level": 3, "ends": 6},
     Level(Measures.STORE, "roots", True, Fraction(3), Fraction(6))),
    ({"state": "t_cuts", "measures": "skill", "of": "woodcutting", "set": "at_least", "level": 2, "ends": None},
     Level(Measures.SKILL, "woodcutting", False, Fraction(2), None)),
    ({"state": "t_starts", "measures": "practice", "of": "woodcutting", "set": "at_least", "level": "1/900", "ends": None},
     Level(Measures.PRACTICE, "woodcutting", False, Fraction(1, 900), None)),
    ({"state": "t_digs", "measures": "running", "of": "dig_roots", "set": "at_least", "level": 1, "ends": None},
     Level(Measures.RUNNING, "dig_roots", False, Fraction(1), None)),
    ({"state": "t_ruled", "measures": "rules", "of": "n1", "set": "at_least", "level": 1, "ends": None},
     Level(Measures.RULES, "n1", False, Fraction(1), None)))
"""The shapes the opening's records have, on things the sheets have now."""
STATES = ({"id": r["state"], "kind": "flag", "odd": True} for r, _ in CASES)
PLAIN = {"id": "t_plain", "kind": "flag"}
MANY = {"id": "t_many", "kind": "count", "odd": True}
WOOD = CASES[1][0]


def lines(*rows: Row) -> str:
    return "\n".join(json.dumps(r) for r in rows)


OWN = lines(*STATES, PLAIN, MANY)


def with_levels(*rows: Row) -> tuple[Catalogue, tuple[str, ...]]:
    """The real sheets without their lines, and these states and levels in the first stretch."""
    found = {p: "" if "/lines" in p else text for p, text in files().items()}
    return compile_found(found | {"i-1/states.jsonl": found["i-1/states.jsonl"].rstrip() + "\n" + OWN,
                                  "i-1/thresholds.jsonl": lines(*(r | {"source": "a test"} for r in rows))})


@cache
def leveled() -> tuple[Catalogue, tuple[str, ...]]:
    return with_levels(*(r for r, _ in CASES))


def test_every_shape_is_read() -> None:
    made, told = leveled()
    assert not [p for p in told if "/t_" in p or "thresholds" in p]
    own = {r["state"] for _, r in raw()["thresholds"]}
    assert own and {s.id: s.level for s in made.states.values() if s.level and s.id not in own} == {StateId(r["state"]): level for r, level in CASES}


def test_the_real_town_counts_them() -> None:
    made, _ = leveled()
    loop = begun(holding(dry_wood=15, roots=4), made, FACTS, {"dig_roots": 1})
    assert {str(r["state"]): counted(loop, r["state"]) for r, _ in CASES} == {
        "t_cold": True, "t_wood": True, "t_low": False, "t_cuts": False, "t_starts": False, "t_digs": True, "t_ruled": False}


def test_no_real_count_is_lost(made: Catalogue) -> None:
    check(made)


def test_a_level_that_cannot_be_is_a_fault() -> None:
    wrong: dict[str, Row] = {
        "a level sets a flag that is `odd`": {"state": "t_plain"}, "a flag that is `odd`": {"state": "t_many"},
        "flag that is `odd`": {"state": "nobodys"}, "no store 'gold'": {"of": "gold"},
        "no skill 'dry_wood'": {"measures": "skill"}, "no skill 'roots'": {"measures": "practice", "of": "roots"}, "no card 'dry_wood'": {"measures": "running"},
        "no crew 'dry_wood'": {"measures": "rules"},
        "it would end where it is set": {"ends": 16}, "'weight' is not a valid Measures": {"measures": "weight"},
        "KeyError 'above'": {"set": "above"}, "not a number": {"level": None}}
    rows = [WOOD | change for change in wrong.values()]
    told = [p for p in with_levels(*rows)[1] if p.startswith("i-1/")]
    assert len([p for p in told if any(w in p for w in wrong)]) == len(rows), told
    for says, row in zip(wrong, rows, strict=True):
        assert any(p.startswith(f"i-1/{row['state']}: ") and says in p for p in told), says


def test_a_second_level_for_a_state_is_a_fault() -> None:
    assert any(p.startswith("i-1/t_wood: ") and "a second level" in p for p in with_levels(WOOD, WOOD)[1])


@pytest.mark.parametrize("change", [{"unheard_of": 1}, {"ends": {"past": 5}}])
def test_a_field_nobody_reads_is_a_fault(change: Row) -> None:
    assert any("thresholds: field" in p for p in with_levels(WOOD | change)[1])
