"""A chapter's end carries the days settled at the end it went on from (verdicts.days_at_end), never counting them again
in silence (tools/chapter_saves.py `before_days`): counting them all costs more than the link (day fifty-three's whenever
end recounting its 56 days ran past CI's 30-minute cap). A link job uploads only the files it wrote, so a link ending on
a piece writes that file again for the link that finishes the chapter, which restores nothing else of that end. Players
are stand-ins: which files a job writes and reads is the subject."""
import re
from pathlib import Path

import pytest

from tests.daytwo.play.player import DayTwoPlayer
from tests.weektwo import ends
from tools import chapter_saves

CHAPTER = "nine"
BEFORE = chapter_saves.BEFORE[CHAPTER]
ROUTE = chapter_saves.SAVED[BEFORE][0]
DAYS = '{"days": [{"line": 3}]}\n'
STAND_IN = DayTwoPlayer.__new__(DayTwoPlayer)
"""Never played: ends.dump is stubbed and the days counted are the subject's inputs."""


@pytest.fixture
def written(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[Path]:
    """The files a job writes, which is what it uploads (ci.yml: the files newer than its stamp), under a root of its own."""
    monkeypatch.setenv("ASHFALL_SAVES_ROOT", str(tmp_path / "job"))

    def dump(p: DayTwoPlayer) -> bytes:
        return b"state"

    monkeypatch.setattr(chapter_saves.ends, "dump", dump)
    found: list[Path] = []
    put = chapter_saves.put

    def recorded(path: Path, data: bytes | str) -> None:
        found.append(path)
        put(path, data)

    monkeypatch.setattr(chapter_saves, "put", recorded)
    return found


def test_a_link_ending_on_a_piece_hands_on_the_days_its_chapters_end_carries(
        written: list[Path], monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """The next link's job restores only this job's files: the days file of the end before the chapter must be among them."""
    path = ends.days_path(BEFORE, ROUTE)
    chapter_saves.put(path, DAYS)
    written.clear()
    chapter_saves.write_piece(CHAPTER, ROUTE, 1, 2, STAND_IN, 0.0)
    assert chapter_saves.piece_path(CHAPTER, ROUTE, 1, 2) in written
    assert path in written, "the piece's job uploads the days file the chapter's end carries"
    job = tmp_path / "job"
    monkeypatch.setenv("ASHFALL_SAVES_ROOT", str(tmp_path / "next"))
    for f in list(written):
        chapter_saves.put(tmp_path / "next" / f.relative_to(job), f.read_bytes())
    assert chapter_saves.before_days(CHAPTER, ROUTE) == ends.days_path(BEFORE, ROUTE)
    assert ends.read_days(BEFORE, ROUTE) == [{"line": 3}]


def test_a_missing_days_file_an_end_carries_fails_naming_it_before_any_write(written: list[Path]):
    expected = str(ends.days_path(BEFORE, ROUTE))
    with pytest.raises(FileNotFoundError, match=re.escape(expected)):
        chapter_saves.write_piece(CHAPTER, ROUTE, 1, 2, STAND_IN, 0.0)
    with pytest.raises(FileNotFoundError, match="fix="):
        chapter_saves.write_end(CHAPTER, ROUTE, STAND_IN, 0.0)
    assert written == []


def test_an_end_carries_the_days_present_and_counts_them_only_where_the_end_before_is_not_saved(
        written: list[Path], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    counted: list[object] = []

    def days_at_end(before: str | None, name: str, p: DayTwoPlayer) -> list[object]:
        counted.append(before)
        return []

    monkeypatch.setattr(chapter_saves.verdicts, "days_at_end", days_at_end)
    chapter_saves.put(ends.days_path(BEFORE, ROUTE), DAYS)
    chapter_saves.write_end(CHAPTER, ROUTE, STAND_IN, 0.0)
    assert counted == [BEFORE] and "days_recount" not in capsys.readouterr().out
    monkeypatch.setitem(chapter_saves.SAVED, BEFORE, ())
    chapter_saves.write_end(CHAPTER, ROUTE, STAND_IN, 0.0)
    assert f"event=chapter_saves.days_recount chapter={CHAPTER} route={ROUTE} reason=unsaved" in capsys.readouterr().out
