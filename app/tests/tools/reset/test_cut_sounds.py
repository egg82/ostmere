"""Which pieces the cutting tool cuts, and from which file."""
import json
from pathlib import Path

import pytest

from tools.cut_sounds import source, wanted


def test_a_piece_is_wanted_once_however_many_sounds_play_it(tmp_path: Path) -> None:
    (tmp_path / "a").mkdir()
    rows = [{"plays": "bed", "asset": "hum"}, {"plays": "once", "asset": ["hum", "knock"]}, {"plays": "stop"}]
    (tmp_path / "a/screen.jsonl").write_text("\n".join(map(json.dumps, rows)))
    assert wanted(tmp_path) == {"hum": "bed", "knock": "once"}
    (tmp_path / "a/screen.jsonl").write_text(json.dumps(rows[2]))
    with pytest.raises(SystemExit):
        wanted(tmp_path)


def test_one_owned_file_is_cut_and_anything_put_together_is_not(tmp_path: Path) -> None:
    (tmp_path / "7.mp3").write_bytes(b"")
    packs = {"freesound": tmp_path, "shop": tmp_path}
    assert source({"from": "owned", "pack": "freesound", "file": "7"}, packs) == tmp_path / "7.mp3"
    assert source({"from": "owned", "pack": "shop", "file": "7.mp3"}, packs) == tmp_path / "7.mp3"
    assert source({"from": "made", "pack": "freesound", "file": "7"}, packs) == "needs_recipe"
    assert source({"from": "owned", "parts": []}, packs) == "needs_recipe"
    assert source({"from": "owned", "pack": "freesound", "file": "8"}, packs) == "no_file"
    assert source({"from": "owned", "pack": "other", "file": "7"}, packs) == "no_pack:other"
