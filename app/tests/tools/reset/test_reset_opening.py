"""The opening is a stretch like the others, with fields and files that no other stretch may have."""
from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import pytest
import sheet_check as check
import sheet_fields as fields
from sheet_model import Record, load
from sheets import ROOT


def rows(path: Path) -> list[Record]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    """The sheets. Only `i-0` and `i-1` can be written to."""
    for path in ROOT.iterdir():
        if path.name not in ("i-0", "i-1"):
            (tmp_path / path.name).symlink_to(path)
    for name in ("i-0", "i-1"):
        (tmp_path / name).mkdir()
        for path in (ROOT / name).iterdir():
            (tmp_path / name / path.name).write_bytes(path.read_bytes())
    return tmp_path


def wrong(tree: Path) -> list[str]:
    sheets = load(tree)
    return check.problems(sheets, tree) + fields.problems(sheets, tree)


def change(tree: Path, name: str, edit: Callable[[list[Record]], object]) -> None:
    path = tree / name
    listed = rows(path) if path.exists() else []
    edit(listed)
    path.write_text("".join(json.dumps(r) + "\n" for r in listed), encoding="utf-8")


def test_the_opening_is_read_like_any_other(tree: Path) -> None:
    assert wrong(tree) == []


def having(field: str) -> Callable[[list[Record]], Record]:
    return lambda listed: next(r for r in listed if field in r)


PLANTS: dict[str, tuple[str, Callable[[list[Record]], object], str]] = {
    "a scene that lands at noon": ("i-0/beats.jsonl", lambda r: r[0].update(lands="noon"), "lands on nothing: 'noon'"),
    "a scene that lands now elsewhere": ("i-1/beats.jsonl", lambda r: r[0].update(lands="now"), "lands on nothing: 'now'"),
    "a scene that lands now and again": ("i-0/beats.jsonl", lambda r: r[0].update(repeats=True), "lands now, so it can't be at_once or repeat"),
    "a tap elsewhere": ("i-1/play.jsonl", lambda r: r[0].update(again="tap"), "tap"),
    "a card that passes elsewhere": ("i-1/play.jsonl", lambda r: r[0].update(passes=True), "`passes` is for the opening alone"),
    "a card that passes and has somebody": ("i-0/play.jsonl", lambda r: having("passes")(r).update(who="player"), "it passes by itself, and has ['who']"),
    "a card that passes in no time": ("i-0/play.jsonl", lambda r: having("passes")(r).update(work_hh=0), "it passes by itself, in no time"),
    "a need's word twice": ("i-0/ui-words.jsonl", lambda r: r.append(next(x for x in r if x["kind"] == "need")), "more than once, as need, need"),
    "a card with nobody": ("i-0/play.jsonl", lambda r: having("who")(r).pop("who"), "nobody does it"),
    "a question with no told elsewhere": ("i-1/offers.jsonl", lambda r: r[0].pop("told"), "no line None"),
    "a standing card with no skill elsewhere": ("i-1/play.jsonl", lambda r: having("makes")(r).update(skill=None), "no skill called None"),
    "a card that glows elsewhere": ("i-1/play.jsonl", lambda r: r[0].update(glows=True), "`glows` is for the opening alone"),
    "a card that is said not to glow": ("i-0/play.jsonl", lambda r: r[0].update(glows=False), "`glows` can only be true"),
    "the same pace elsewhere": ("i-1/rates.jsonl", lambda r: r[0].update(same_pace=True), "`same_pace` is for the opening alone"),
    "the same pace of no level": ("i-0/rates.jsonl", lambda r: next(x for x in r if x["acts"]["on"] == "store").update(same_pace=True), "only a level has the same pace"),
    "by the hand-hour elsewhere": ("i-1/rates.jsonl", lambda r: r[0]["acts"].update(per="hand_hour"), "per hand_hour isn't in the vocabulary"),
    "by the hand-hour of no card": ("i-0/rates.jsonl", lambda r: next(x for x in r if x["acts"].get("per") == "hand_hour")["acts"].pop("for"), "by the `hand_hour`"),
    "a word of the opening elsewhere": ("i-1/rates.jsonl", lambda r: r[0]["acts"].update(of="fullness"), "of fullness isn't in the vocabulary"),
    "a word nobody has": ("i-0/rates.jsonl", lambda r: r[0]["acts"].update(of="mist"), "of mist isn't in the vocabulary"),
    "an item nobody has": ("i-0/play.jsonl", lambda r: having("makes")(r)["makes"].append({"what": "mist", "amount": 1}), "no item called mist"),
    "a list of words elsewhere": ("i-1/ui-words.jsonl", lambda r: r.append({"id": "x"}), "ui-words.jsonl is for the opening alone"),
    "a kind of file nobody knows": ("i-0/moods.jsonl", lambda r: r.append({"id": "x"}), "no such kind of file: moods.jsonl"),
    "opens elsewhere": ("i-1/opens.jsonl", lambda r: r.append({"id": "stones", "kind": "store", "when": "always"}), "opens.jsonl is for the opening alone"),
    "opens with an unknown field": ("i-0/opens.jsonl", lambda r: r[0].update(mood=1), "opens damp_wood: no field mood"),
    "opens no store": ("i-0/opens.jsonl", lambda r: r[0].update(id="mist"), "no store 'mist'"),
    "opens on nothing": ("i-0/opens.jsonl", lambda r: r[0].update(when="gone"), "no state called 'gone'"),
    "a page part that never opens": ("i-0/screen.jsonl", lambda r: r.remove(next(x for x in r if x["id"] == "ring")), "nothing opens ring"),
    "a level with an unknown field": ("i-0/thresholds.jsonl", lambda r: r[0].update(mood=1), "no field mood"),
    "a level elsewhere": ("i-1/thresholds.jsonl", lambda r: r.append({"state": "cold"}), "thresholds.jsonl is for the opening alone"),
    "a level of no state": ("i-0/thresholds.jsonl", lambda r: r[0].update(state="gone"), "a level sets a flag that is `odd`"),
    "a level that ends where it is set": ("i-0/thresholds.jsonl", lambda r: r[0].update(ends=1), "it would end where it is set"),
    "a second level": ("i-0/thresholds.jsonl", lambda r: r.append(r[0]), "a second level for this state"),
    "a need with an unknown field": ("i-0/needs.jsonl", lambda r: r[0]["fill"].update(mood=1), "no field fill.mood"),
    "a need elsewhere": ("i-1/needs.jsonl", lambda r: r.append({"need": "warmth"}), "needs.jsonl is for the opening alone"),
    "a need filled by nothing": ("i-0/needs.jsonl", lambda r: r[0]["fill"].update(rate=None), "a fill names a rate or a card, and not both"),
    "a need filled by no rate": ("i-0/needs.jsonl", lambda r: r[0]["fill"].update(rate="gone"), "no rate 'gone'"),
    "a need that tells of nothing": ("i-0/needs.jsonl", lambda r: r[0].update(slows=None), "slower hands or of a rate"),
    "what is carried, elsewhere": ("i-1/carried.jsonl", lambda r: r.append({"keeps": "state", "id": "cart_news"}), "carried.jsonl is for the opening alone"),
    "what is carried, with an unknown field": ("i-0/carried.jsonl", lambda r: r[0].update(mood=1), "no field mood"),
    "what is carried and isn't there": ("i-0/carried.jsonl", lambda r: r[0].update(id="gone"), "carries what isn't there: 'gone'"),
    "a scene record of another stretch's, carried": ("i-0/carried.jsonl", lambda r: r.append({"keeps": "outlives", "id": "track", "until": "seen:B5"}), "carries what isn't there: 'track'"),
    "a scene record, carried until nothing": ("i-0/carried.jsonl", lambda r: r.append({"keeps": "outlives", "id": "camp_fire", "until": "gone"}), "no state called 'gone'"),
    "carried in no way": ("i-0/carried.jsonl", lambda r: r[0].update(keeps="mist"), "can't be kept as 'mist'"),
    "carried until nothing": ("i-0/carried.jsonl", lambda r: having("until")(r).update(until="gone"), "no state called 'gone'"),
}


@pytest.mark.parametrize("name", PLANTS)
def test_a_planted_fault_is_found(tree: Path, name: str) -> None:
    path, edit, said = PLANTS[name]
    change(tree, path, edit)
    assert any(said in w for w in wrong(tree)), wrong(tree)[:5]


LAST = {"when": "always", "light": "day"}


@pytest.mark.parametrize(("stretch", "field", "value", "found"), [
    ("i-0", "second_day", "gone", "second_day: no state called 'gone'"), ("i-1", "second_day", "gone", "`second_day` is for the opening alone"),
    ("i-0", "light", [LAST | {"when": "gone"}, LAST], "light: no state called 'gone'"), ("i-1", "light", [LAST], "`light` is for the opening alone"),
    ("i-0", "light", [LAST | {"light": "noon"}], "light: no light 'noon'"), ("i-0", "light", [LAST | {"when": "cart_news"}], "light: the last case isn't `always`")])
def test_a_field_of_the_opening_alone(tree: Path, stretch: str, field: str, value: object, found: str) -> None:
    path = tree / stretch / "stretch.json"
    path.write_text(json.dumps(json.loads(path.read_text(encoding="utf-8")) | {field: value}), encoding="utf-8")
    assert any(found in w for w in wrong(tree))
