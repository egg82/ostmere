"""The lists beside the stretches' folders: read whole when they are split, and holding every field of what a rate acts on."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
import sheet_fields as fields
from sheet_model import Record, load, shared
from sheet_standing import needs
from sheets import ROOT

SHEETS = load(ROOT)
AT = [s.id for s in SHEETS].index("i-1")
"""The stretch that the faults are planted in."""


def test_a_split_list_is_read_whole_and_in_order(tmp_path: Path) -> None:
    for name, ids in (("words-2", ["c"]), ("words-1", ["a", "b"]), ("other", ["x"])):
        (tmp_path / f"{name}.jsonl").write_text("".join(json.dumps({"id": i}) + "\n" for i in ids), encoding="utf-8")
    assert [r["id"] for r in shared(tmp_path, "words")] == ["a", "b", "c"]
    with pytest.raises(FileNotFoundError):
        shared(tmp_path, "gone")


@pytest.mark.parametrize("key", ["on", "op", "of", "per", "scope", "for", "in"])
def test_a_rate_that_acts_on_something_unlisted_is_found(key: str) -> None:
    sheets = copy.deepcopy(SHEETS)
    rate: Record = sheets[AT]["rates"][0]
    rate["acts"][key] = "no such thing"
    assert fields.problems(SHEETS, ROOT) == []
    assert f"{sheets[AT].id}: rate {rate['id']}: {key} no such thing isn't in the vocabulary" in fields.problems(sheets, ROOT)


def test_a_scene_record_can_be_named_with_its_stretch_and_its_fire_is_a_rate() -> None:
    sheets = copy.deepcopy(SHEETS)
    first, later = sheets[0]["scene"][0], sheets[1]["scene"][0]
    later["takes_over"], later["fire_of"] = [f"{sheets[0].id}/{first['id']}"], ["i-1/barn"]
    found = [x for x in fields.problems(sheets, ROOT) if f"scene {later['id']} " in x]
    assert found == [f"{sheets[1].id}: scene {later['id']} draws the fire of i-1/barn, which is no rate"]


def test_a_sound_may_be_of_a_later_fire_and_of_none_that_is_no_rate() -> None:
    sheets = copy.deepcopy(SHEETS)
    bed: Record = next(s for s in sheets[0]["screen"] if s.get("plays") == "bed")
    bed["fire_of"] = [f"{sheets[1].id}/{sheets[1]['rates'][0]['id']}"]
    assert fields.problems(sheets, ROOT) == []
    bed["fire_of"] = ["i-1/barn"]
    assert fields.problems(sheets, ROOT) == [f"{sheets[0].id}: sound {bed['id']} is of the fire of i-1/barn, which is no rate"]


def test_a_rate_cuts_a_later_rate_but_none_that_is_missing_and_only_by_times() -> None:
    sheets = copy.deepcopy(SHEETS)
    sheet, rate = next((s, r) for s in sheets for r in s["rates"] if "cuts" in r)
    later = sheets[-1]["rates"][0]["id"]
    rate["cuts"] = [f"{sheets[-1].id}/{later}"]
    assert fields.problems(sheets, ROOT) == []
    rate["cuts"] = ["i-1/barn"]
    assert fields.problems(sheets, ROOT) == [f"{sheet.id}: rate {rate['id']} cuts i-1/barn, which is no rate"]
    other: Record = next(r for r in sheet["rates"] if r["acts"]["op"] == "add")
    del rate["cuts"]
    other["cuts"] = [f"{sheet.id}/{rate['id']}"]
    assert fields.problems(sheets, ROOT) == [f"{sheet.id}: rate {other['id']} cuts {sheet.id}/{rate['id']}, which only a times can"]


def test_a_scene_record_that_takes_over_none_is_found() -> None:
    sheets = copy.deepcopy(SHEETS)
    sheets[AT]["scene"][0]["takes_over"] = ["barn"]
    assert f"{sheets[AT].id}: scene {sheets[AT]['scene'][0]['id']} takes over barn, which isn't an earlier one" in fields.problems(sheets, ROOT)


@pytest.mark.parametrize("tap", [True, {"name": "a hen"}, {"name": " ", "spot": "lamps_near"}, {"name": "a hen", "spot": "no_such"}, {"name": "a hen", "spot": "follows"}])
def test_a_tap_with_nothing_to_mark_or_say_is_found(tap: Record | bool) -> None:
    sheets = copy.deepcopy(SHEETS)
    line: Record = sheets[AT]["lines"][0]
    line["tap"] = tap
    assert f"{sheets[AT].id}: line {line['id']}: its tap needs a name and a spot in a picture" in fields.problems(sheets, ROOT)
    line["tap"] = {"name": "a hen", "spot": "lamps_near"}
    assert fields.problems(sheets, ROOT) == []


@pytest.mark.parametrize("change", [{"caption": ""}, {"caption": []}, {"caption": [{"when": "seen:K1", "caption": "A hen"}]}, {"caption": "A hen", "plays": "stop"}, {"caption": "A hen", "sound": None}])
def test_a_caption_with_no_sound_to_tell_of_is_found(change: Record) -> None:
    sheets = copy.deepcopy(SHEETS)
    played: Record = next(s for s in sheets[AT]["screen"] if s.get("plays") == "once")
    played.update(change)
    if change.get("sound", "") is None:
        del played["sound"]
    assert f"{sheets[AT].id}: screen {played['id']}: a caption goes on a sound that plays, in words" in fields.problems(sheets, ROOT)


@pytest.mark.parametrize("change", [{"hour": "dusk"}, {"hour": "night", "sound": None}])
def test_an_hour_that_is_none_or_on_no_sound_is_found(change: Record) -> None:
    sheets = copy.deepcopy(SHEETS)
    played: Record = next(s for s in sheets[0]["screen"] if s.get("plays") == "once")
    played.update(change)
    if change.get("sound", "") is None:
        del played["sound"]
    assert f"{sheets[0].id}: screen {played['id']}: an hour is day or night, and goes on a sound" in fields.problems(sheets, ROOT)


@pytest.mark.parametrize("change", [{"hour": "dusk"}, {"hour": "night", "sound": None}])
def test_an_hour_that_is_none_or_on_no_sound_is_found(change: Record) -> None:
    sheets = copy.deepcopy(SHEETS)
    played: Record = next(s for s in sheets[0]["screen"] if s.get("plays") == "once")
    played.update(change)
    if change.get("sound", "") is None:
        del played["sound"]
    assert f"{sheets[0].id}: screen {played['id']}: an hour is day or night, and goes on a sound" in fields.problems(sheets, ROOT)


def test_a_page_word_that_is_there_twice_is_found() -> None:
    ui = shared(ROOT, "ui-words")
    assert list(fields.twice(ui)) == []
    again = next(w for w in ui if w["kind"] == "heading")
    assert list(fields.twice([*ui, {**again, "kind": "state"}])) == [f"ui-words: {again['id']} is there more than once, as heading, state"]


def test_a_crew_with_no_name_and_a_name_with_no_crew_are_found() -> None:
    ui = shared(ROOT, "ui-words")
    assert list(fields.crews(SHEETS, ui)) == []
    named = [w for w in ui if w["id"] != "crew:road"] + [{"id": "crew:party", "kind": "crew"}]
    assert list(fields.crews(SHEETS, named)) == ["ui-words: crew:party is the name of no crew with a row", "ui-words: crew:road is missing"]


def test_a_crew_works_only_cards_there_are() -> None:
    sheets = copy.deepcopy(SHEETS)
    crew = next(c for s in sheets for c in s["crews"] if c.get("works"))
    crew["works"] = ["gone"]
    assert any(f"crew {crew['crew']} works gone, which is no card" in p for p in fields.crews(sheets, shared(ROOT, "ui-words")))


def test_a_card_with_no_upside_and_an_upside_that_is_wrong_are_found() -> None:
    ui = shared(ROOT, "ui-words")
    assert list(fields.upsides(SHEETS, ui)) == []
    row = next(w for w in ui if w["kind"] == "upside" and w["id"] == "larder_floor")
    others = [w for w in ui if w is not row]
    assert list(fields.upsides(SHEETS, others)) == ["ui-words: the upside of larder_floor is missing"]
    assert list(fields.upsides(SHEETS, [*ui, {**row, "id": "cut_wood"}])) == ["ui-words: the upside of cut_wood is for no card that has one"]
    assert list(fields.upsides(SHEETS, [*ui, row])) == ["ui-words: larder_floor has more than one upside"]
    assert list(fields.upsides(SHEETS, [*others, {**row, "text": "x" * 41}])) == ["ui-words: the upside of larder_floor is over 40 characters"]


def test_a_person_left_as_before_with_nothing_before_is_found() -> None:
    sheets = copy.deepcopy(SHEETS)
    first: Record = next(p for p in reversed(sheets[AT]["people"]) if p["day"])
    for person in sheets[AT]["people"]:
        if person["person"] == first["person"] and person["day"]:
            person["day"]["before"] = {"spot": "day"}
    assert any(f"{first['person']}: no earlier day to read its spot from" in found for found in fields.problems(sheets, ROOT))


def test_a_rate_or_an_answer_that_names_no_rate_of_its_own_sheet_is_found() -> None:
    sheets = copy.deepcopy(SHEETS)
    sheet = next(s for s in sheets if s["rates"] and s["offers"])
    rate, offer = sheet["rates"][0], sheet["offers"][0]
    rate["after"] = {"rate": rate["id"], "days": 0}
    offer["answers"][0]["claimed_by"] = "no_such"
    found = fields.problems(sheets, ROOT)
    assert f"{sheet.id}: rate {rate['id']}: it can't pay after {rate['after']}" in found
    assert f"{sheet.id}: offer {offer['id']}: no rate here called no_such" in found


@pytest.mark.parametrize(("change", "wrong"), [
    ({"share_to": "no_such"}, "its share can't go to no_such, which is no standing card"),
    ({"share_to": "scavenge", "retired_by": None}, "its share can't go on, because nothing retires it"),
    ({"share_to": [{"when": "seen:no_such", "card": "scavenge"}]}, "no_such"),
])
def test_a_share_that_goes_on_to_nothing_is_found(change: Record, wrong: str) -> None:
    sheets = copy.deepcopy(SHEETS)
    card: Record = next(c for c in sheets[AT]["play"] if "share_to" in c)
    card.update(change)
    if change.get("retired_by", "") is None:
        del card["retired_by"]
    assert any(f"card {card['id']}: " in x and wrong in x for x in fields.problems(sheets, ROOT))


def test_a_hurt_that_names_a_flag_and_no_person_is_found() -> None:
    sheets = copy.deepcopy(SHEETS)
    flag = next(s["id"] for s in sheets[AT]["states"] if s["kind"] == "flag")
    rate = sheets[AT]["rates"][0]
    rate["hurt"], rate["acts"] = "work", rate["acts"] | {"of": flag}
    assert f"{sheets[AT].id}: rate {rate['id']}: a hurt is of a person, not of the flag {flag}" in fields.problems(sheets, ROOT)


def test_a_claim_with_no_word_and_a_word_for_no_claim_are_found() -> None:
    sheets = copy.deepcopy(SHEETS)
    sheets[AT]["rates"][0]["claim_as"] = "claim_nothing"
    found = list(fields.claims(sheets, [{"id": "claim_left", "kind": "claim"}]))
    assert "ui-words: claim_nothing is missing" in found and "ui-words: claim_left is the name of no claim" in found


def test_a_load_names_two_rates() -> None:
    sheets = load(ROOT, "i-1")
    sheets[0]["rates"][0]["load"] = {"rate": "i-1/r_barn", "worth": "i-1/r_barn"}
    assert f"{sheets[0].id}: rate {sheets[0]['rates'][0]['id']}: no rate called i-1/r_barn for its load" in fields.problems(sheets, ROOT)


def test_abilities_name_people_and_skills_there_are() -> None:
    row = {"person": "nobody_here", "cant": ["juggling"], "slow": ["cooking"], "good": ["cooking"]}
    assert list(fields.abilities(SHEETS, [row])) == ["abilities: nobody_here is nobody", "abilities: nobody_here has juggling, which no job in a mix has",
                                                     "abilities: nobody_here has a skill twice"]


def test_a_closed_crew_without_a_reason_is_found() -> None:
    assert "ui-words: stays:post is missing" in list(fields.closed(SHEETS, []))


@pytest.mark.parametrize(("change", "wrong"), [
    ({"on": [{"out": 1, "of": ["i-1/barn"], "slows": 10}]}, "need tired: there is no i-1/barn"),
    ({"on": [{"empty": "gold", "slows": 10}]}, "need tired: there is no gold"),
    ({"met_by": ["rest_town", "nap"]}, "need tired: no card called nap"),
    ({"met_by": []}, "card rest_town: it isn't in the list of what meets tired"),
])
def test_a_need_that_names_nothing_real_is_found(change: Record, wrong: str) -> None:
    rows, words = shared(ROOT, "needs"), shared(ROOT, "ui-words")
    assert list(needs(SHEETS, rows, words)) == []
    assert list(needs(SHEETS, [r | change if r["id"] == "tired" else r for r in rows], words)) == [wrong]
