"""A kind's data (writer/kinds.py): the loader keeps every field; a record lens outside a log kind, a name that is not a
single lowercase word, a lens weight below 1, an empty pool and an unknown key are each refused."""
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from ashfall_app.writer.kinds import load_kinds
from tests.kills import kills
from tests.writer.fixture_kinds import ARRIVAL, QUEST

FIXTURE = Path(__file__).parent / "kinds.json"
Raw = dict[str, Any]


def test_the_loader_keeps_every_field():
    assert ARRIVAL.log and ARRIVAL.max_words == 20 and ARRIVAL.facts == ("who",)
    assert [(lens.id, lens.ending, lens.weight) for lens in ARRIVAL.lenses] == [
        ("plain", "record", 2), ("object", "turn", 1), ("quoted", "turn", 3)]
    assert len(ARRIVAL.pools["carried"]) == 7 and ARRIVAL.pools["carried"][5] == {"thing": "t5", "state": "s5"}
    assert not QUEST.log and QUEST.pools == {} and QUEST.max_words == 25


def load_edited(tmp_path: Path, edit: Callable[[Raw], None]) -> None:
    raw = json.loads(FIXTURE.read_text(encoding="utf-8"))
    edit(raw)
    path = tmp_path / "kinds.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    load_kinds(path)


def test_an_unedited_copy_loads(tmp_path: Path):
    def edit(raw: Raw) -> None:
        pass
    load_edited(tmp_path, edit)


@kills(5)
def test_a_record_lens_outside_a_log_kind_is_refused(tmp_path: Path):
    def edit(raw: dict[str, Any]) -> None:
        raw["quest.emergent"]["lenses"][0]["ending"] = "record"
    with pytest.raises(ValueError, match="record lens outside a log kind"):
        load_edited(tmp_path, edit)


@kills(6)
@pytest.mark.parametrize("where", ["fact", "pool", "attribute"])
def test_a_name_that_is_not_one_lowercase_word_is_refused(tmp_path: Path, where: str):
    def edit(raw: dict[str, Any]) -> None:
        a = raw["arrival"]
        if where == "fact":
            a["facts"] = ["drawn_by"]
        elif where == "pool":
            a["pools"]["came for"] = a["pools"].pop("lure")
        else:
            a["pools"]["lure"][0] = {"Came": "x"}
    with pytest.raises(ValueError, match="not a single lowercase word"):
        load_edited(tmp_path, edit)


@pytest.mark.parametrize("where,key,value,match", [
    ("lens", "weight", 0, "weight below 1"),
    ("pools", "lure", [], "pool lure is empty"),
    ("lens", "weigth", 2, "unknown keys"),
    ("kind", "lenses", [], "at least one lens"),
    ("lens", "ending", "twist", "ending"),
])
def test_bad_data_is_refused(tmp_path: Path, where: str, key: str, value: object, match: str):
    def edit(raw: Raw) -> None:
        kind: Raw = raw["arrival"]
        target: Raw = {"kind": kind, "pools": kind["pools"], "lens": kind["lenses"][1]}[where]
        target[key] = value
    with pytest.raises(ValueError, match=match):
        load_edited(tmp_path, edit)
