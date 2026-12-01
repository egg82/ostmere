"""The writer keeps a saved end under today's key and removes one under any other (tools/chapter_saves.py): a rewrite after a
change plays only the chapters whose key is new."""
from pathlib import Path

import pytest

from tests.weektwo import ends, keys
from tests.weektwo.routes import BEFORE, SAVED, UNREAD, unread
from tools import chapter_saves


def test_prune_removes_a_directory_no_chapter_keys_and_keeps_todays(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("ASHFALL_SAVES_ROOT", str(tmp_path))
    (tmp_path / ends.key("eight")).mkdir()
    (tmp_path / "0123456789abcdef").mkdir()
    (tmp_path / "stray.txt").write_text("not a directory")
    assert chapter_saves.prune(tmp_path) == ["0123456789abcdef"]
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted([ends.key("eight"), "stray.txt"])


def test_prune_removes_readings_and_rebased_saves_derived_by_other_code_and_keeps_todays(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """A change to the checks keeps every key (keys.derived): the files derived from a kept end by the code before it go,
    and the end itself, its manifest and today's derived files stay."""
    monkeypatch.setenv("ASHFALL_SAVES_ROOT", str(tmp_path))
    kept = [ends.player_path("eight", "typical"), ends.manifest("eight"), ends.readings_path("eight", 0), ends.rebased_path("eight")]
    old = [ends.golden("eight") / "readings-eight-0.json", ends.golden("eight") / "rebased-0123456789ab-eight.json"]
    for f in (*kept, *old):
        chapter_saves.put(f, "x")
    assert chapter_saves.prune(tmp_path) == [f"{ends.key('eight')}/{f.name}" for f in sorted(old)]
    assert sorted(ends.golden("eight").iterdir()) == sorted(kept)


def test_a_file_under_todays_key_is_present_and_one_under_another_key_is_not(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("ASHFALL_SAVES_ROOT", str(tmp_path))
    here = ends.player_path("nine", "typical")
    assert not chapter_saves.present(here)
    chapter_saves.put(here, b"x")
    assert chapter_saves.present(here)
    other = tmp_path / "0123456789abcdef" / here.name
    other.parent.mkdir()
    other.write_bytes(b"x")
    assert here.parent.name == ends.key("nine") and not chapter_saves.present(ends.player_path("eleven", "typical"))


def test_each_part_names_chapters_and_together_the_parts_name_every_chapter():
    named = {c for part in chapter_saves.ALL for c in chapter_saves.chapters_of(frozenset({part}))}
    assert named == set(keys.ORDER) and chapter_saves.chapters_of(frozenset()) == []


def test_a_readings_part_writes_one_file_per_heavy_step_and_a_rerun_reads_nothing(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Whatever way the steps are grouped into parts, each reading is the file for its step number, so a part split
    differently later finds the readings already there."""
    monkeypatch.setenv("ASHFALL_SAVES_ROOT", str(tmp_path))
    heavy = [("V1", 0), ("V1", 2), ("V2", 1), ("V3", 0)]
    read: list[tuple[str, int]] = []

    def decides(step: object, rules: object) -> bool:
        read.append(next(key for key in heavy if step == f"{key}"))
        return True

    def through(chapter: str) -> object:
        return type("P", (), {"rules": None})()

    def visits(p: object, later: object) -> list[object]:
        return [type("V", (), {"label": label, "steps": [f"{(label, i)}" for i in range(3)]})() for label in ("V1", "V2", "V3")]

    def steps(p: object, later: object) -> list[tuple[str, int]]:
        return heavy

    monkeypatch.setattr(chapter_saves, "typical_through", through)
    monkeypatch.setattr(chapter_saves.verdicts, "chapter_visits", visits)
    monkeypatch.setattr(chapter_saves.verdicts, "heavy_steps", steps)
    monkeypatch.setattr(chapter_saves.counters, "decides", decides)
    monkeypatch.setitem(chapter_saves.READINGS, "readings-test", (("eight", 1, 3), ("eight", 3, None)))
    chapter_saves.write_readings("readings-test")
    assert read == heavy[1:] and ends.saved_readings("eight") == {key: True for key in heavy[1:]}
    assert sorted(ends.golden("eight").iterdir()) == [ends.readings_path("eight", i) for i in (1, 2, 3)]
    read.clear()
    chapter_saves.write_readings("readings-test")
    assert read == []


def test_a_chapter_no_later_chapter_plays_on_from_is_unread_and_takes_the_routes_of_the_one_before():
    saved = {"week1": ("a", "b", "c"), "one": ("a", "b")}
    assert unread(("week1", "one", "two"), {"one": "week1", "two": "one"}, saved) == {"two": ("a", "b")}
    last = keys.ORDER[-1]
    assert UNREAD == {last: SAVED[BEFORE[last]]} and last not in SAVED, "today the newest chapter's ends are the unread ones"
    assert chapter_saves.chapters_of(frozenset({chapter_saves.UNREAD_PART})) == [last]


class _End:
    """A stand-in saved end: equal to any other, as the same play's end is (ends.differs)."""

    def __init__(self) -> None:
        self.landed = 1


def test_the_unread_part_writes_the_ends_of_a_chapter_no_later_chapter_reads_and_a_rerun_rechecks_them(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """A planted chapter after the last, with no chapter playing on from it: the part still plays each route's end from the
    end before and saves it, which the links (written from SAVED) never do; a rerun plays each again, compares it with the
    end kept and rewrites nothing (under RECHECK, as the nightly runs)."""
    monkeypatch.setenv("ASHFALL_SAVES_ROOT", str(tmp_path))
    monkeypatch.setenv(chapter_saves.RECHECK, "1")
    planted = "planted"
    monkeypatch.setattr(chapter_saves, "UNREAD", unread((*keys.ORDER, planted), BEFORE | {planted: "fortyfour"},
                                                        SAVED | {"fortyfour": ("typical", "sharp")}))

    def key(chapter: str) -> str:
        return chapter

    def laters(chapter: str, name: str) -> tuple[()]:
        return ()

    monkeypatch.setattr(ends, "key", key)
    monkeypatch.setitem(BEFORE, planted, "fortyfour")
    monkeypatch.setattr(chapter_saves, "laters", laters)
    played: list[tuple[str, str]] = []

    def load(chapter: str, name: str, later: object) -> object:
        played.append((chapter, name))
        return _End()

    def play_on(p: object, later: object) -> object:
        return p

    monkeypatch.setattr(chapter_saves.ends, "load", load)
    monkeypatch.setattr(chapter_saves, "play_on", play_on)
    def dump(p: object) -> bytes:
        return b"end"

    monkeypatch.setattr(chapter_saves.ends, "dump", dump)
    assert chapter_saves.write_unread()
    assert played == [("fortyfour", "typical"), ("fortyfour", "sharp")]
    assert [f.read_bytes() for f in chapter_saves.unread_files()] == [b"end", b"end"]
    assert {f.name for f in chapter_saves.unread_files()} == {f"{planted}-typical.pickle.xz", f"{planted}-sharp.pickle.xz"}
    played.clear()
    assert chapter_saves.write_unread()
    assert played == [("fortyfour", "typical"), (planted, "typical"), ("fortyfour", "sharp"), (planted, "sharp")]
    assert [f.read_bytes() for f in chapter_saves.unread_files()] == [b"end", b"end"]
