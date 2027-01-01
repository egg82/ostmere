"""tools/scene/pieces/poses.jsonl says which state shows each pose the sheets ask of each person. No bought art is read:
a state's name comes from the person's recipe and people.toml, so the poses are made from a plain walking sheet."""
import json
import sys
from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from PIL import Image, ImageDraw

SCENE = Path(__file__).resolve().parents[4] / "tools" / "scene"
sys.path.insert(0, str(SCENE))
from pieces import build, figures, poses, things   # tools/scene, on the path from the line above
from pieces.people import beds
from tests.scene.pieces.blank import bedroll

SHEETS = build.ROOT / "content/reset/sheets"
Pair = tuple[str, str]


def asked(sheets: Path = SHEETS) -> set[Pair]:
    """Every person and pose of the people records; a record with a `piece` is about those pieces. Where `before` gives
    the pose, it is another record's (format.md), and this one's words are only for a reader."""
    out: set[Pair] = set()
    for f in sorted(sheets.glob("*/people.jsonl")):
        for record in map(json.loads, f.read_text().splitlines()):
            piece = record.get("piece") or record["person"]
            for who in [piece] if isinstance(piece, str) else piece:
                out |= {(who, record[t]["pose"]) for t in ("day", "night")
                        if record[t] and "pose" not in (record[t].get("before") or {})}
    return out


def made_states() -> dict[str, set[str]]:
    """The states the build makes for each person piece."""
    sheet = Image.new("RGBA", (78, 144))
    ImageDraw.Draw(sheet).rectangle((7, 7, 70, 137), fill=(200, 60, 40, 255))
    recipes, table = build.recipes(), build.people()
    out: dict[str, set[str]] = {}
    for row in build.rows():
        if row["kind"] != "person":
            continue
        recipe = recipes[row["id"]]
        names = {n for n in recipe if not n.startswith("_")}
        if "_sheet" in recipe:
            names |= set(figures.poses({"_sheet": sheet}, table["people"].get(row["id"], {}), table["wear"]))
        out[row["id"]] = {poses.state_of(n) for n in names}
    return out | {who: out[piece] for who, piece in build.todays()["uses"].items()}


@pytest.fixture
def states(monkeypatch: pytest.MonkeyPatch) -> dict[str, set[str]]:
    held = things.Thing(Image.new("RGBA", (3, 9), "red"), (1, 4), "one")

    def thing(name: str, marked: bool = False) -> things.Thing:
        return held

    def worn(who: figures.Figure, chain: str, *asked: object) -> figures.Figure:
        return who   # a wear changes pixels, not names
    monkeypatch.setattr(beds, "bedroll", bedroll)
    monkeypatch.setattr(figures, "thing", thing)
    monkeypatch.setattr(figures, "worn", worn)
    return made_states()


def rows() -> list[dict[str, Any]]:
    return [json.loads(line) for line in (SCENE / "pieces/poses.jsonl").read_text().splitlines()]


def pose_problems(table: list[dict[str, Any]], wanted: set[Pair], states: Mapping[str, set[str]]) -> list[str]:
    """`unseen` is a pose that nobody is drawn in, and the only one that names no state."""
    have = Counter((r["person"], r["pose"]) for r in table)
    out = [f"no row: {p}: {pose}" for p, pose in wanted - set(have)]
    out += [f"left over: {p}: {pose}" for p, pose in set(have) - wanted]
    out += [f"two rows: {p}: {pose}" for (p, pose), n in have.items() if n > 1]
    for r in table:
        person, state, fit = r["person"], r["state"], r["fit"]
        if state is None:
            sound = fit == "unseen"
        else:
            sound = fit in ("best", "near") and state in states.get(person, set())
        if not sound:
            out.append(f"not a state of theirs: {person}: {state} ({fit})")
        if (fit == "near") > bool(r["wants"]) or (fit == "best" and r["wants"]):
            out.append(f"wants does not go with {fit}: {person}: {r['pose']}")
    return sorted(out)


def test_every_pose_asked_has_one_row_naming_a_state_that_is_made(states: dict[str, set[str]]):
    assert len(states) > 60 and len(asked()) > 1000
    assert pose_problems(rows(), asked(), states) == []


def test_a_pose_taken_from_the_record_before_is_not_asked(tmp_path: Path):
    side = {"pose": "sits"}
    records = [{"person": "a", "day": side, "night": side | {"pose": "as before", "before": {"pose": "day"}}},
               {"person": "a", "day": {"pose": "stands", "before": {"spot": "day"}}, "night": None}]
    (tmp_path / "i-1").mkdir()
    (tmp_path / "i-1/people.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
    assert asked(tmp_path) == {("a", "sits"), ("a", "stands")}


def test_planted_faults_in_the_poses_are_caught():
    row: dict[str, Any] = {"person": "a", "pose": "sits", "state": "sitting", "fit": "best", "wants": None}
    states = {"a": {"sitting"}}
    assert pose_problems([row], {("a", "sits")}, states) == []
    assert pose_problems([], {("a", "sits")}, states) == ["no row: a: sits"]
    assert pose_problems([row, row], {("a", "sits")}, states) == ["two rows: a: sits"]
    assert pose_problems([row], set(), states) == ["left over: a: sits"]
    assert pose_problems([row | {"state": "flying"}], {("a", "sits")}, states) == ["not a state of theirs: a: flying (best)"]
    assert pose_problems([row | {"state": None, "fit": "none"}], {("a", "sits")}, states) == ["not a state of theirs: a: None (none)"]
    assert pose_problems([row | {"fit": "near"}], {("a", "sits")}, states) == ["wants does not go with near: a: sits"]


def test_a_picture_is_a_view_of_one_state():
    names = ["front_1", "pack_left_3", "standing_lamp_back", "heavy_coat_sitting_right", "crawling_2", "asleep"]
    assert [poses.state_of(n) for n in names] == ["walking", "pack_walking", "standing_lamp", "heavy_coat_sitting", "crawling", "asleep"]
