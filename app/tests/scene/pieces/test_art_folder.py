"""tools/scene/pieces/art_folder.py lays out the folder the page asks for drawings in, from the builds' own."""
import json
from pathlib import Path

import pytest

from tests.scene.pieces.blank import build
from pieces import art_folder   # tools/scene, on the path from blank.py


def built(out: Path, piece: str, **drawings: str) -> Path:
    (out / piece).mkdir(parents=True)
    for name, inside in drawings.items():
        (out / piece / f"{name}.png").write_text(inside)
    states = {name: {"file": f"{piece}/{name}.png"} for name in drawings}
    (out / "manifest.json").write_text(json.dumps({piece: {"kind": "prop", "states": states}}))
    return out


@pytest.fixture
def grounds(tmp_path: Path) -> Path:
    (tmp_path / "drawings").mkdir()
    (tmp_path / "drawings/town.png").write_text("ground")
    return tmp_path / "drawings"


def test_a_later_build_wins_the_whole_piece(tmp_path: Path, grounds: Path):
    builds = [built(tmp_path / "1", "well", full="old", dry="old"), built(tmp_path / "2", "well", full="new")]
    art_folder.lay_out(tmp_path / "assets", builds, grounds, {})
    there = {str(f.relative_to(tmp_path / "assets/art")): f.read_text() for f in (tmp_path / "assets/art").rglob("*.png")}
    assert there == {"pieces/well/full.png": "new", "drawings/town.png": "ground"}


def test_whoever_is_drawn_as_another_piece_has_its_drawings(tmp_path: Path, grounds: Path):
    art_folder.lay_out(tmp_path / "assets", [built(tmp_path / "1", "a", asleep="a")], grounds, {"b": "a"})
    assert (tmp_path / "assets/art/pieces/b/asleep.png").read_text() == "a"


def test_a_file_the_tables_ask_for_and_nobody_made_is_named(tmp_path: Path):
    (tmp_path / "fire").mkdir()
    for name in ("smoke_1", "smoke_still"):
        (tmp_path / "fire" / f"{name}.png").touch()
    loop = {"piece": "fire", "state": "smoke", "file": "smoke", "frames": 2, "ms": 160}
    assert art_folder.missing(tmp_path, {("fire", "smoke"), ("well", "full")}, [loop]) == ["fire/smoke_2.png", "well/full.png"]


def test_what_the_tables_ask_for_is_read_from_both():
    asked = art_folder.asked()
    assert len(asked) > 700 and {piece for piece, _ in asked} >= set(build.todays()["uses"])
