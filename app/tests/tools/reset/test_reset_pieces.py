"""The pieces' rows and the records that name them: each planted fault is found."""
from __future__ import annotations

import copy
from collections.abc import Callable
from pathlib import Path

import pytest
import sheet_pieces as pieces
from sheet_model import Record, load, shared
from sheets import ROOT

SHEETS = load(ROOT)
ROWS = shared(ROOT, "pieces")


def found(monkeypatch: pytest.MonkeyPatch, rows: list[Record], records: dict[str, list[Record]] | None = None) -> list[str]:
    sheets = copy.deepcopy(SHEETS)
    for kind, more in (records or {}).items():
        sheets[0].records[kind] += more

    def instead(_root: Path, _kind: str) -> list[Record]:
        return rows
    monkeypatch.setattr(pieces, "shared", instead)
    return pieces.problems(sheets, ROOT)


def first(rows: list[Record], source: str) -> Record:
    return next(r for r in rows if r["from"] == source and "file" in r) if source in ("owned", "made") else next(r for r in rows if r["from"] == source)


def test_the_sheets_as_they_stand_have_none() -> None:
    assert ROWS
    assert pieces.problems(SHEETS, ROOT) == []


ROW_PLANTS: dict[str, tuple[str, Callable[[Record], object], str]] = {
    "from nowhere": ("owned", lambda r: r.update({"from": "bought"}), "from can't be 'bought'"),
    "made with no how": ("made", lambda r: r.pop("how"), "made, and no how"),
    "drawn with no how": ("drawn", lambda r: r.pop("how"), "drawn, and no how"),
    "no credit": ("owned", lambda r: r.pop("credit"), "owned, and no credit"),
    "no file": ("owned", lambda r: r.pop("file"), "owned, and no file"),
    "no pack": ("owned", lambda r: r.pop("pack"), "has no pack"),
    "no box": ("owned", lambda r: r.update(kind="prop", box=[]), "has no box"),
    "a path from home": ("owned", lambda r: r.update(file="~/x.png"), "~/x.png isn't a path inside a pack"),
    "missing with a file": ("missing", lambda r: r.update(file="x.png"), "missing, and it has a file"),
}


@pytest.mark.parametrize("plant", ROW_PLANTS)
def test_a_faulty_row_is_found(plant: str, monkeypatch: pytest.MonkeyPatch) -> None:
    source, spoil, says = ROW_PLANTS[plant]
    rows = copy.deepcopy(ROWS)
    row = first(rows, source)
    spoil(row)
    assert any(x.startswith(f"piece {row['id']}: ") and says in x for x in found(monkeypatch, rows))


def test_a_row_declared_twice_or_wanted_by_none_is_found(monkeypatch: pytest.MonkeyPatch) -> None:
    spare = first(ROWS, "owned") | {"id": "spare"}
    assert found(monkeypatch, [*ROWS, ROWS[0], spare]) == [f"piece {ROWS[0]['id']} is declared 2 times", "piece spare: no record wants it"]


HAD, GONE = first(ROWS, "owned")["id"], first(ROWS, "missing")["id"]
RECORD_PLANTS: dict[str, tuple[str, Record, str]] = {
    "no such piece": ("scene", {"art": "a hen", "piece": "no_such"}, "no piece called no_such"),
    "missing and named": ("scene", {"art": "missing: a hen", "piece": HAD}, "its art is missing, and it names a piece"),
    "had and not": ("people", {"sprite": "a hen", "piece": [GONE]}, "nothing it names is had, and its sprite doesn't say missing"),
    "a picture picked by ear": ("scene", {"art": "a hen", "piece": HAD, "asset": HAD}, "only a sound has an asset"),
    "picked from elsewhere": ("screen", {"sound": "a hen", "piece": HAD, "asset": "other"}, "its asset other isn't one of its pieces"),
    "picked and missing": ("screen", {"sound": "a hen", "piece": [HAD, GONE], "asset": GONE}, f"its asset {GONE} is missing"),
}


@pytest.mark.parametrize("plant", RECORD_PLANTS)
def test_a_record_at_odds_with_its_pieces_is_found(plant: str, monkeypatch: pytest.MonkeyPatch) -> None:
    kind, record, says = RECORD_PLANTS[plant]
    assert found(monkeypatch, ROWS, {kind: [{"id": "x"} | record]}) == [f"{SHEETS[0].id}: {kind} x: {says}"]
