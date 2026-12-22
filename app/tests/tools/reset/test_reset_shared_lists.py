"""The lists beside the stretches' folders: read whole when they are split, and holding every field of what a rate acts on."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
import sheet_fields as fields
from sheet_model import Record, load, shared
from sheets import ROOT

SHEETS = load(ROOT)


def test_a_split_list_is_read_whole_and_in_order(tmp_path: Path) -> None:
    for name, ids in (("words-2", ["c"]), ("words-1", ["a", "b"]), ("other", ["x"])):
        (tmp_path / f"{name}.jsonl").write_text("".join(json.dumps({"id": i}) + "\n" for i in ids), encoding="utf-8")
    assert [r["id"] for r in shared(tmp_path, "words")] == ["a", "b", "c"]
    with pytest.raises(FileNotFoundError):
        shared(tmp_path, "gone")


@pytest.mark.parametrize("key", ["on", "op", "of", "per", "scope", "for"])
def test_a_rate_that_acts_on_something_unlisted_is_found(key: str) -> None:
    sheets = copy.deepcopy(SHEETS)
    rate: Record = sheets[0]["rates"][0]
    rate["acts"][key] = "no such thing"
    assert fields.problems(SHEETS, ROOT) == []
    assert f"{sheets[0].id}: rate {rate['id']}: {key} no such thing isn't in the vocabulary" in fields.problems(sheets, ROOT)


def test_a_scene_record_that_takes_over_none_is_found() -> None:
    sheets = copy.deepcopy(SHEETS)
    sheets[0]["scene"][0]["takes_over"] = ["barn"]
    assert f"{sheets[0].id}: scene {sheets[0]['scene'][0]['id']} takes over barn, which isn't an earlier one" in fields.problems(sheets, ROOT)
