"""The sum language on a made-up stretch: what it reads, what it refuses, the number a fixed sum gives, and what the check finds."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import sheet_check as check
from sheet_model import FILES, Record, Sheet

from ashfall_app.design.sum_index import Bad, Index
from ashfall_app.design.sum_language import parse
from sums.values import value

WORDS = [{"id": "nails", "kind": "item"}]
NAMES = ["game:known", "people:eating"]
CARD: Record = {
    "id": "shed", "stages": 2, "work_hh": 6, "crosses": True, "hours_out": 8, "who": {"slots": [{"when": "way=long", "slots": 3}, {"when": "always", "slots": 1}], "least": 1},
    "inputs": [{"when": "way=long", "inputs": {"nails": 10}}, {"when": "party:shed>=3", "inputs": {"nails": 8}}, {"when": "always", "inputs": {"nails": 4}}],
    "pays": [{"what": "nails, a few", "amount": 2}], "outcomes": [{"id": "all well", "odds": [{"when": "lit", "odds": 0.5}, {"when": "always", "odds": 0.25}]}],
}
SHEET = Sheet("i-1", {}, {k: [] for k in FILES} | {
    "states": [{"id": "heap", "kind": "count"}, {"id": "lit", "kind": "flag"}, {"id": "way", "kind": "choice", "values": ["long", "short"]}],
    "rates": [{"id": "r_slow", "amount": -0.25}],
    "play": [CARD, {"id": "rack", "stages": None, "work_hh": 1, "who": "anyone", "inputs": {}, "makes": [{"what": "nails", "amount": 3}]}],
    "offers": [{"id": "o_door", "answers": [{"id": "open", "cost": {"nails": 5}}]}],
    "beats": [{"id": "B1", "gives": [{"what": "nails", "amount": 7}]}],
    "people": [{"person": "n1"}],
})
INDEX = Index([SHEET], WORDS, NAMES, {"n1"})

GOOD = ("12", "0.5", "-3 + 4", "heap * 2", "rate:i-1/r_slow", "input:shed.nails*all", "work:shed", "stages:shed", "away", "visited:start",
        "days:B1", "store:nails", "lasts:nails", "cost:o_door.open.nails", "pays:shed.nails", "gives:B1.nails", "makes:rack.nails",
        "out:shed - flats:shed", "odds:shed.all_well@lit@3", "input:shed.nails@way=long@sent=n1", "slots:shed", "people:eating", "game:known",
        "say:way", "max(1, heap - 2) * (3 + up(game:known / 2))", "min(1, 2, 3)", "round(2.4) + down(1.5) + abs(-1)")


@pytest.mark.parametrize("text", GOOD)
def test_a_sum_is_read(text: str) -> None:
    parse(text, INDEX)


REFUSED = {
    "rate:i-1/r_none": "unknown rate", "rate:r_slow": "needs its stretch", "store:gold": "unknown store", "work:barn": "unknown card",
    "input:shed.glue": "takes no glue", "game:unheard": "not in sum-names", "people:unheard": "not in sum-names", "lit": "not a count",
    "barn": "unknown name", "say:lit": "needs a choice", "say:way + 1": "stands alone", "cost:o_door.shut.nails": "unknown answer",
    "cost:o_window.open.nails": "bad cost", "odds:shed.all_bad": "no outcome", "days:B9": "unknown beat", "odds:shed.all_well@dark": "unknown state",
    "input:shed.nails@way=wide": "no value wide", "input:shed.nails@sent=n9": "unknown person", "work:shed@3": "only goes on",
    "makes:shed.nails": "makes no nails", "out:rack": "no hours_out", "lasts:nails*all": "only goes on input", "(1 + 2": "expected",
    "1 + 2)": "left over", "1 2": "left over", "1 +": "unexpected", "min(1)": "wrong number", "": "unexpected", "1 ? 2": "cannot read",
}


@pytest.mark.parametrize("text", REFUSED)
def test_a_sum_is_refused(text: str) -> None:
    with pytest.raises(Bad, match=REFUSED[text]):
        parse(text, INDEX)


@pytest.mark.parametrize(("text", "want"), [
    ("rate:i-1/r_slow * 4", -1), ("abs(rate:i-1/r_slow)", 0.25), ("stages:shed * work:shed", 12), ("makes:rack.nails", 3),
    ("cost:o_door.open.nails + gives:B1.nails + pays:shed.nails", 14), ("there:shed / 24", 8 / 24), ("out:shed", None), ("flats:shed", None),
    ("input:shed.nails", None), ("input:shed.nails@way=long", 10), ("input:shed.nails@way=short@3", 8), ("input:shed.nails*all@way=long", 20),
    ("odds:shed.all_well", None), ("odds:shed.all_well@lit", 50), ("odds:shed.all_well@!lit", 25), ("slots:shed@way=long", 3), ("slots:shed", None),
    ("away + 1", None), ("heap", None), ("1 / 0", None),
])
def test_the_number_a_sum_gives(text: str, want: float | None) -> None:
    assert value(parse(text, INDEX), INDEX) == want


ROW: Record = {"stretch": "i-1", "from": "nails for the shed", "source": "input:shed.nails"}


def found(root: Path, rows: list[Record], fill: str | Record | None = None) -> list[str]:
    line: Record = {"id": "l1", "in": "card:shed", "seq": 1, "who": "telling", "when": "always", "text": "{n}",
                    "fills": {"n": fill or {"from": "nails for the shed", "example": "four"}}}
    sheet = Sheet("i-1", {"opens": "always", "ends": "always"}, SHEET.records | {"lines": [line], "beats": [], "offers": [], "play": [CARD], "people": []})
    for stem, records in (("ui-words", WORDS), ("sum-names", [{"name": n} for n in NAMES]), ("sums", rows)):
        (root / f"{stem}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    return check.sum_problems([sheet], root)


def test_a_noun_with_no_noun_named_is_refused(tmp_path: Path) -> None:
    assert found(tmp_path, [ROW | {"as": "noun:nail"}]) == []
    assert found(tmp_path, [ROW | {"as": "noun"}]) == ["i-1: sum 'nails for the shed' (line l1): `noun` names no noun: write noun:<word>"]


def test_a_blank_with_its_sum_is_passed(tmp_path: Path) -> None:
    assert found(tmp_path, [ROW]) == []
    assert found(tmp_path, [], "input:shed.nails") == []
    assert found(tmp_path, [], "heap") == []


@pytest.mark.parametrize(("rows", "says"), [
    ([], "i-1: line l1: no sum for 'nails for the shed' (1 line(s))"),
    ([ROW | {"source": ""}], "i-1: sum 'nails for the shed' (line l1): no sum"),
    ([ROW | {"source": "input:shad.nails"}], "i-1: sum 'nails for the shed' (line l1): unknown card shad"),
    ([ROW | {"source": "(heap + 1"}], "i-1: sum 'nails for the shed' (line l1): expected ')' at '' in '(heap + 1'"),
    ([ROW | {"source": [{"when": "gone", "source": "1"}, {"when": "always", "source": "2"}]}], "i-1: sum 'nails for the shed' (line l1): no state called 'gone' in 'gone'"),
    ([ROW | {"source": [{"when": "lit", "source": "1"}]}], "i-1: sum 'nails for the shed' (line l1): no sum that always fits"),
    ([ROW, ROW], "i-1: sum 'nails for the shed' is declared 2 times"),
    ([ROW, ROW | {"from": "nails for the barn"}], "i-1: sum 'nails for the barn': no line has that blank"),
])
def test_a_faulty_sum_is_found(tmp_path: Path, rows: list[Record], says: str) -> None:
    assert found(tmp_path, rows) == [says]


@pytest.mark.parametrize(("fill", "says"), [
    ("hep", "no state called 'hep'"), ("input:shed.glue", "shed takes no glue"), ("stage:barn", "unknown card barn"), ("store:nails", "a fill can't be 'store:nails'"),
])
def test_a_fill_that_names_nothing_is_found(tmp_path: Path, fill: str, says: str) -> None:
    assert found(tmp_path, [], fill) == [f"i-1: line l1: {{n}}: {says}"]
