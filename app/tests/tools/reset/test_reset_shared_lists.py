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


@pytest.mark.parametrize("key", ["on", "op", "of", "per", "scope", "for", "in"])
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


@pytest.mark.parametrize("tap", [True, {"name": "a hen"}, {"name": " ", "spot": "lamps_near"}, {"name": "a hen", "spot": "no_such"}, {"name": "a hen", "spot": "follows"}])
def test_a_tap_with_nothing_to_mark_or_say_is_found(tap: Record | bool) -> None:
    sheets = copy.deepcopy(SHEETS)
    line: Record = sheets[0]["lines"][0]
    line["tap"] = tap
    assert f"{sheets[0].id}: line {line['id']}: its tap needs a name and a spot in a picture" in fields.problems(sheets, ROOT)
    line["tap"] = {"name": "a hen", "spot": "lamps_near"}
    assert fields.problems(sheets, ROOT) == []


@pytest.mark.parametrize("change", [{"caption": ""}, {"caption": []}, {"caption": [{"when": "seen:K1", "caption": "A hen"}]}, {"caption": "A hen", "plays": "stop"}, {"caption": "A hen", "sound": None}])
def test_a_caption_with_no_sound_to_tell_of_is_found(change: Record) -> None:
    sheets = copy.deepcopy(SHEETS)
    played: Record = next(s for s in sheets[0]["screen"] if s.get("plays") == "once")
    played.update(change)
    if change.get("sound", "") is None:
        del played["sound"]
    assert f"{sheets[0].id}: screen {played['id']}: a caption goes on a sound that plays, in words" in fields.problems(sheets, ROOT)


def test_a_page_word_that_is_there_twice_is_found() -> None:
    ui = shared(ROOT, "ui-words")
    assert list(fields.twice(ui)) == []
    again = next(w for w in ui if w["kind"] == "heading")
    assert list(fields.twice([*ui, {**again, "kind": "state"}])) == [f"ui-words: {again['id']} is there more than once, as heading, state"]


def test_a_person_left_as_before_with_nothing_before_is_found() -> None:
    sheets = copy.deepcopy(SHEETS)
    first: Record = next(p for p in reversed(sheets[0]["people"]) if p["day"])
    for person in sheets[0]["people"]:
        if person["person"] == first["person"] and person["day"]:
            person["day"]["before"] = {"spot": "day"}
    assert any(f"{first['person']}: no earlier day to read its spot from" in found for found in fields.problems(sheets, ROOT))
