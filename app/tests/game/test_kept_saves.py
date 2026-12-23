"""EN76: a save from every released format loads with everything it recorded, and the save's types can't change without a step."""
import json
from pathlib import Path
from typing import cast

from ashfall_app.game.codec import Json
from ashfall_app.game.save import decode, encode
from ashfall_app.game.versions import RELEASED, SAVE_FORMAT, STEPS, Step, upgraded
from tests.game.kept_saves import KEPT, leaves, lost, shape_now, shape_problems, touched, trimmed
from tests.game.late_save import late_save


def test_the_formats_are_numbered_without_a_gap():
    assert list(STEPS) == list(range(1, SAVE_FORMAT))


def test_nothing_is_kept_before_the_release_and_every_format_after_it():
    if RELEASED:
        assert shape_problems(KEPT, SAVE_FORMAT, shape_now()) == []
    else:
        assert not list(KEPT.glob("*")), "a kept save, but game/versions.py says nothing is released"


def test_every_kept_save_loads_with_all_it_had():
    files = sorted(KEPT.glob("*.json"))
    assert len(files) == (SAVE_FORMAT if RELEASED else 0)
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert lost(json.loads(text), json.loads(encode(decode(text))), touched(STEPS, int(path.stem))) == [], path.name


def kept_doc() -> dict[str, Json]:
    return cast(dict[str, Json], trimmed(json.loads(encode(late_save()))))


def test_the_save_that_would_be_kept_loads_and_has_every_kind_of_thing():
    doc = kept_doc()
    assert decode(json.dumps(doc)) and lost(doc, json.loads(encode(decode(json.dumps(doc)))), ()) == []
    assert len(leaves(doc)) > 500


def test_a_changed_type_is_seen(tmp_path: Path):
    shape = shape_now()
    assert ".economy.cards.*.stage int\n" in shape
    assert len(shape_problems(tmp_path, 1, shape)) == 2, "neither file is there"
    (tmp_path / "1.json").write_text("{}")
    (tmp_path / "1.shape.txt").write_text(shape)
    assert shape_problems(tmp_path, 1, shape) == []
    [was, now] = shape_problems(tmp_path, 1, shape.replace(".economy.cards.*.stage int", ".economy.cards.*.stage str"))
    assert was.endswith(".economy.cards.*.stage int") and now.endswith(".economy.cards.*.stage str")
    [added] = shape_problems(tmp_path, 1, shape + ".new int\n")
    assert added.endswith(".new int")


def drop_seed_part(doc: dict[str, Json]) -> dict[str, Json]:
    return {**doc, "actions": cast(int, doc["actions"]) + 1, "added": []}


def test_a_step_that_loses_something_is_seen_unless_it_says_so():
    doc = kept_doc()
    silent, honest = Step(drop_seed_part, ()), Step(drop_seed_part, ("actions", "added"))
    new = upgraded(doc, {1: silent}, 2)
    assert new["format"] == 2 and doc["format"] == 1
    assert lost(doc, new, touched({1: silent}, 1)) == ["actions", "added"]
    assert lost(doc, new, touched({1: honest}, 1)) == []
    assert lost(doc, new, touched({1: honest}, 2)) == ["actions", "added"], "a step before the save's format covers nothing"


def test_steps_run_in_order_from_the_saves_own_format():
    steps = {n: Step(lambda d, n=n: {**d, "ran": [*cast(list[Json], d["ran"]), n]}, ("ran",)) for n in (1, 2, 3)}
    assert upgraded({"format": 2, "ran": []}, steps, 4) == {"format": 4, "ran": [2, 3]}


def test_true_and_one_are_not_the_same_value():
    assert lost({"a": True, "b": {}}, {"a": 1, "b": {"c": 1}}, ()) == ["a", "b", "b.c"]
    assert lost({"cards": {"x": {"stage": 1, "pile": 2}}}, {"cards": {"x": {"stage": 2, "pile": 3}}}, ("cards.*.stage",)) == ["cards.x.pile"]
