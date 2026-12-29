"""The list of sounds with no recording picked (tools/unpicked_sounds.py, SC74)."""
import json
from pathlib import Path

import pytest

from tools.unpicked_sounds import SHEETS, unpicked


def test_it_lists_what_plays_as_silence(tmp_path: Path) -> None:
    rows: list[dict[str, object]] = [
        {"id": "picked", "sound": "a", "piece": "p", "asset": "p", "plays": "once"},
        {"id": "candidates", "sound": "a", "piece": "p", "plays": "bed"},
        {"id": "missing", "sound": "missing: a", "plays": "once"},
        {"id": "as_picked", "sound": "a", "same_as": "s-1/picked", "plays": "bed"},
        {"id": "as_unpicked", "sound": "a", "same_as": "s-1/candidates", "plays": "bed"},
        {"id": "quiet", "sound": "nothing", "plays": "silence"},
        {"id": "quiet_but_drips", "sound": "drips", "piece": "drip", "plays": "silence"},
        {"id": "stopped", "sound": "a", "plays": "stop"},
        {"id": "a_change_of_screen", "lines": []},
    ]
    (tmp_path / "s-1").mkdir()
    (tmp_path / "s-1" / "screen.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    assert unpicked(tmp_path) == ["s-1/candidates", "s-1/missing", "s-1/as_unpicked", "s-1/quiet_but_drips"]


def test_it_reads_the_sheets_and_says_ids_only() -> None:
    names = unpicked(SHEETS)
    assert names and all(n.count("/") == 1 and " " not in n for n in names)


def test_a_folder_with_no_sounds_is_a_fault(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        unpicked(tmp_path)
