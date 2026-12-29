"""tools/return_times.py is a readout, so what it must never do is report a run that measured nothing."""
from pathlib import Path

import pytest

from tools.return_times import NothingMeasured, moved, town_files


def test_a_town_that_is_not_there_is_refused(tmp_path: Path) -> None:
    (tmp_path / "i-1.save").write_text("{}")
    with pytest.raises(NothingMeasured, match="i-2, i-3"):
        town_files(tmp_path)


def test_a_visit_that_did_not_play_the_time_away_is_refused() -> None:
    moved(100, 160, 60)
    with pytest.raises(NothingMeasured):
        moved(100, 100, 60)
