"""Where everybody and everything stands: a spot in a picture, or what they go with."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
import sheet_places as places
from sheet_model import Record, load, shared
from sheets import ROOT

SHEETS = load(ROOT)
AT = [s.id for s in SHEETS].index("i-1")
"""The stretch that the faults are planted in."""


@pytest.mark.parametrize(("change", "wrong"), [
    ({"spot": "no_such"}, "no spot called no_such"),
    ({"spot": "follows"}, "`follows` and `with` go together"),
    ({"spot": "yard", "with": {"person": "lucy"}}, "`follows` and `with` go together"),
    ({"spot": "follows", "with": {"person": "nobody_such"}}, "it can't go with {'person': 'nobody_such'}"),
    ({"spot": "follows", "with": {"person": "lucy", "card": "clay_hearth"}}, "it can't go with {'person': 'lucy', 'card': 'clay_hearth'}"),
    ({"spot": "work"}, "`work` and `idle` go together"),
    ({"spot": "work", "idle": "none"}, "no spot called none"),
    ({"spot": [{"when": "seen:K1", "spot": "yard"}]}, "no spot that always holds"),
    ({"spot": [{"when": "seen:no_such", "spot": "yard"}, {"when": "always", "spot": "yard"}]}, "no seen called 'no_such' in 'seen:no_such'"),
])
def test_somebody_who_stands_nowhere_is_found(change: Record, wrong: str) -> None:
    sheets = [*SHEETS[:AT], copy.deepcopy(SHEETS[AT]), *SHEETS[AT + 1:]]
    person: Record = next(p for p in sheets[AT]["people"] if p["person"] == "lucy" and p["day"])
    person["day"] = {"at": "the yard", "pose": "standing", **change}
    assert places.problems(SHEETS, ROOT) == []
    assert places.problems(sheets, ROOT) == [f"{sheets[AT].id}: lucy: {wrong}"]


@pytest.mark.parametrize(("change", "wrong"), [
    ({"reached": [{"when": "city_open", "text": "Over the causeway."}]}, "page post: no text that always holds"),
    ({"became": [{"when": "seen:no_such", "text": "Shut."}]}, "page post: no seen called 'no_such' in 'seen:no_such'"),
])
def test_a_place_says_how_it_is_reached_and_what_it_became(tmp_path: Path, change: Record, wrong: str) -> None:
    for name in ("pages", "pictures", "spots", "maps", "ui-words"):
        records = [r | change if r.get("place") == "post" else r for r in shared(ROOT, name)]
        (tmp_path / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    assert places.problems(SHEETS, tmp_path) == [wrong]


@pytest.mark.parametrize("page", ["barn", "road:barn"])
def test_words_stand_only_on_a_page_that_is_there(page: str) -> None:
    sheets = [copy.deepcopy(SHEETS[0]), *SHEETS[1:]]
    row = sheets[0]["screen"][0]
    row["page"] = page
    assert places.problems(sheets, ROOT) == [f"{sheets[0].id}: {row['id']}: no page called {page}"]


@pytest.mark.parametrize(("to", "wrong"), [({"card": "clay_hearth"}, []), (None, []), ({"card": "barn"}, ["it can't lead to {'card': 'barn'}"]), ({"person": "lucy"}, ["it can't lead to {'person': 'lucy'}"]),
                                             ({"card": ["clay_hearth", "walk_edge"]}, []), ({"card": ["clay_hearth", "barn"]}, ["it can't lead to {'card': ['clay_hearth', 'barn']}"])])
def test_a_line_leads_only_to_something_there(to: Record | None, wrong: list[str]) -> None:
    sheets = [*SHEETS[:AT], copy.deepcopy(SHEETS[AT]), *SHEETS[AT + 1:]]
    line = next(x for x in sheets[AT]["lines"] if x["in"] == "goal")
    line["leads"] = to
    assert places.problems(sheets, ROOT) == [f"{sheets[AT].id}: {line['id']}: {w}" for w in wrong]


@pytest.mark.parametrize("there", [{"person": "lucy"}, {"piece": "camp_fire"}, {"card": "clay_hearth"}])
def test_somebody_can_go_with_a_person_a_thing_or_a_card(there: Record) -> None:
    sheets = [*SHEETS[:AT], copy.deepcopy(SHEETS[AT]), *SHEETS[AT + 1:]]
    sheets[AT]["people"][0]["day"] = {"at": "beside it", "pose": "standing", "spot": "follows", "with": there}
    assert places.problems(sheets, ROOT) == []


def test_a_thing_never_drawn_and_a_card_with_no_real_spot_are_found() -> None:
    sheets = [*SHEETS[:AT], copy.deepcopy(SHEETS[AT]), *SHEETS[AT + 1:]]
    thing, card = sheets[AT]["scene"][0], sheets[AT]["play"][0]
    thing["day"] = thing["night"] = None
    card["spot"] = "follows"
    assert places.problems(sheets, ROOT) == [f"{sheets[AT].id}: scene {thing['id']}: drawn neither by day nor by night", f"{sheets[AT].id}: card {card['id']}: no spot called follows"]


@pytest.mark.parametrize(("stem", "change", "wrong"), [
    ("pages", {"name": [{"when": "seen:B14", "name": "The town"}]}, "page town: no name that always holds"),
    ("pages", {"picture": [{"when": "always", "picture": "barn"}]}, "page town: no picture called barn"),
    ("spots", {"instead": [{"when": "seen:no_such", "spot": "yard"}]}, "no seen called 'no_such' in 'seen:no_such'"),
    ("spots", {"instead": [{"when": "always", "spot": "work"}]}, "no spot called work"),
    ("pictures", {"ash": "!seen:no_such"}, "no seen called 'no_such' in '!seen:no_such'"),
    ("pictures", {"ash_over": [[0, 0, 961, 40]]}, "picture town: no part of it is [0, 0, 961, 40]"),
    ("pictures", {"views": [{"when": "seen:B8", "size": [768, 448]}]}, "picture town: no view that always holds"),
    ("pictures", {"views": [{"when": "seen:B8", "size": [576, 448]}, {"when": "always", "size": [640, 384]}]},
     "a later view is larger than the one before it, so the picture would shrink"),
    ("maps", {"when": "seen:no_such"}, "no seen called 'no_such' in 'seen:no_such'"),
    ("maps", {"title": "no_such"}, "no word called no_such"),
    ("maps", {"marks": [{"place": "barn", "at": [1, 1]}]}, "no page called barn"),
    ("maps", {"names": [{"text": "map_ashwood", "at": [1, 833], "when": "always"}]}, "map_ashwood: 1, 833 is off the sheet"),
    ("maps", {"ground": [{"id": "x", "what": "x", "when": "always"}]}, "x: it needs one of at, line and box"),
    ("maps", {"ground": [{"id": "x", "what": "x", "when": "always", "at": [{"when": "seen:K1", "at": [1, 1]}]}]}, "x: no at that always holds"),
    ("maps", {"ground": [{"id": "x", "what": "x", "when": "always", "line": [[1, 1], [961, 1]]}]}, "x: 961, 1 is off the sheet"),
    ("maps", {"ground": [{"id": "x", "what": "x", "when": "always", "at": [1, 1]}] * 2}, "two things called x"),
    ("maps", {"rim_from": "always", "rim": [{"id": "x", "when": "seen:no_such", "at": [1, 1]}]}, "x: no seen called 'no_such' in 'seen:no_such'"),
    ("maps", {"lamps": {"when": "always", "line": [[1, -1]]}}, "lamps: 1, -1 is off the sheet"),
])
def test_a_page_a_picture_or_a_spot_with_a_bad_case_is_found(tmp_path: Path, stem: str, change: Record, wrong: str) -> None:
    for name in ("pages", "pictures", "spots", "maps", "ui-words"):
        records = shared(ROOT, name)
        if name == stem:
            records[0].update(change)
        (tmp_path / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    found = places.problems(SHEETS, tmp_path)
    assert len(found) == 1 and found[0].endswith(wrong)


@pytest.mark.parametrize(("backdrop", "seats", "wrong"), [("hall", "fire_far", "no seats called fire_far in hall"), ("map", None, "no seats called None in map"), ("hall", ["hall_bench_back", "fire_far"], "no seats called fire_far in hall")])
def test_a_scene_with_nowhere_to_stand_in_its_picture_is_found(backdrop: str, seats: str | list[str] | None, wrong: str) -> None:
    sheets = [copy.deepcopy(SHEETS[0]), *SHEETS[1:]]
    beat = sheets[0]["beats"][0]
    beat.update({"backdrop": backdrop} | ({"seats": seats} if seats else {}))
    assert places.problems(sheets, ROOT) == [f"{sheets[0].id}: beats {beat['id']}: {wrong}"]
