"""tools/scene/pieces/files.jsonl says which file shows a state that isn't one file of its own name: one side of somebody, or
the frames of a loop. No bought art is read (blank.py)."""
import json
from typing import Any

import pytest

from tests.scene.pieces.blank import SCENE, build, drawings, states
from charts import build as charts   # tools/scene, on the path from blank.py
from pieces import files   # tools/scene, on the path from blank.py

ROW: dict[str, Any] = {"piece": "a", "state": "sitting", "file": "sitting_front", "frames": None, "ms": None}


@pytest.fixture(scope="module")
def made() -> dict[str, set[str]]:
    with pytest.MonkeyPatch.context() as patch:
        return drawings(patch, [r["id"] for r in build.rows()])


@pytest.fixture(scope="module")
def burning() -> dict[str, dict[str, str]]:
    book = build.recipes()
    with pytest.MonkeyPatch.context() as patch:
        return {piece: build.burning(book.get(piece, {}), names) for piece, names in states(patch, [r["id"] for r in build.rows()]).items()}


def test_the_table_is_what_the_builds_drawings_give(made: dict[str, set[str]], burning: dict[str, dict[str, str]]):
    people = {r["id"] for r in build.rows() if r["kind"] == "person"}
    table = [json.loads(line) for line in (SCENE / "pieces/files.jsonl").read_text().splitlines()]
    assert len(made) > 250 and len(people) > 60
    assert table == files.rows(made, people, build.todays()["uses"], burning) + charts.rows()


def test_every_state_the_other_tables_name_is_a_file(made: dict[str, set[str]]):
    made = made | {who: made[piece] for who, piece in build.todays()["uses"].items()}
    shown = {(r["piece"], r["state"]): r for r in map(json.loads, (SCENE / "pieces/files.jsonl").read_text().splitlines())}
    asked = [(r["person"], r["state"]) for r in map(json.loads, (SCENE / "pieces/poses.jsonl").read_text().splitlines()) if r["state"]]
    lost: list[tuple[str, str]] = []
    for piece, state in asked:
        row = shown.get((piece, state))
        if (row["file"] if row else state) not in made[piece]:
            lost.append((piece, state))
    assert len(asked) > 1000 and lost == []


def test_somebody_is_seen_from_the_front_and_else_from_a_side():
    assert files.rows({"a": {"sitting_back", "sitting_front", "sitting_left"}}, {"a"}, {}) == [ROW]
    assert files.rows({"a": {"bending_left", "bending_right"}}, {"a"}, {}) == [ROW | {"state": "bending", "file": "bending_right"}]


def test_a_walk_is_its_first_step():
    steps = {f"{side}_{n}" for side in ("front", "back") for n in (1, 2, 3)} | {"crawling_1", "crawling_2"}
    assert [(r["state"], r["file"]) for r in files.rows({"a": steps}, {"a"}, {})] == [("crawling", "crawling_1"), ("walking", "front_1")]


def test_a_loop_has_its_frames_and_how_long_each_is_shown():
    frames = {f"smoke_{n}" for n in range(1, 9)} | {"smoke_still", "ember"}
    assert files.rows({"fire": frames}, set(), {}) == [{"piece": "fire", "state": "smoke", "file": "smoke", "frames": 8, "ms": 160}]


def test_a_things_stages_and_a_whole_file_have_no_row():
    assert files.rows({"wall": {"stage_1", "stage_2"}, "a": {"asleep"}}, {"a"}, {}) == []


def test_whoever_is_another_piece_has_its_rows():
    assert files.rows({"a": {"sitting_front"}}, {"a"}, {"b": "a"}) == [ROW, ROW | {"piece": "b"}]
