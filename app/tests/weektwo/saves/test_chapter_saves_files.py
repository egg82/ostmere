"""The writer keeps a saved end under today's key and removes one under any other (tools/chapter_saves.py): a rewrite after a
change plays only the chapters whose key is new."""
from dataclasses import replace
from pathlib import Path

import pytest

from tests.weektwo import ends, keys, rebased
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


def test_an_edit_to_the_rules_alone_renames_every_rebased_save_and_nothing_else(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """A rebased save's stamp holds the checkpoint as encoded under today's full rules, so a rules edit in a later chapter,
    which re-keys no earlier chapter, must still name every rebased save anew (the full run's rebased parts rewrite it),
    while the chapters' keys and the other saved files keep their names; prune then drops the ones under the old rules."""
    monkeypatch.setenv("ASHFALL_SAVES_ROOT", str(tmp_path))
    rules = ends.rules3()

    def names() -> tuple[list[Path], list[str], Path, Path]:
        return ([ends.rebased_path(c) for c in keys.ORDER if c in rebased.OLD], [ends.key(c) for c in keys.ORDER],
                ends.readings_path("eight", 0), ends.player_path("eight", "typical"))

    before = names()
    chapter_saves.put(before[0][0], "x")
    last = replace(rules.stores[-1], cap=rules.stores[-1].cap + 1)
    edited = replace(rules, stores=(*rules.stores[:-1], last))
    monkeypatch.setattr(ends, "rules3", lambda: edited)
    after = names()
    assert len(before[0]) > 1 and not set(before[0]) & set(after[0])
    assert after[1:] == before[1:]
    assert chapter_saves.prune(tmp_path) == [f"{before[0][0].parent.name}/{before[0][0].name}"]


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


def test_an_open_span_whose_play_has_far_more_steps_than_the_table_fails_before_reading(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    """The last span of a chapter is open, so it reads the steps content added past the table's count; when those would carry
    the part past what one job may take, the part stops at once and names the count the table's row needs, instead of
    reading on until the job's limit cancels it."""
    monkeypatch.setenv("ASHFALL_SAVES_ROOT", str(tmp_path))
    table = chapter_saves.saves_plan.load()
    known = chapter_saves.saves_plan.heavy_count(table, "eight")
    dear = max(table["readings"]["eight"]["steps_s"])
    read: list[object] = []

    def run(heavy: int) -> bool:
        def through(chapter: str) -> object:
            return type("P", (), {"rules": None})()

        def visits(p: object, later: object) -> list[object]:
            return [type("V", (), {"label": "V1", "steps": list(range(heavy))})()]

        def steps(p: object, later: object) -> list[tuple[str, int]]:
            return [("V1", i) for i in range(heavy)]

        def decides(step: object, rules: object) -> bool:
            read.append(step)
            return True

        monkeypatch.setattr(chapter_saves, "typical_through", through)
        monkeypatch.setattr(chapter_saves.verdicts, "chapter_visits", visits)
        monkeypatch.setattr(chapter_saves.verdicts, "heavy_steps", steps)
        monkeypatch.setattr(chapter_saves.counters, "decides", decides)
        return chapter_saves.write_readings("readings-test")

    monkeypatch.setitem(chapter_saves.READINGS, "readings-test", (("eight", known - 1, None),))
    monkeypatch.setitem(chapter_saves.PREDICTED, "readings-test", chapter_saves.saves_plan.LONE_MAX_S - 2 * dear)
    assert run(known + 2) and len(read) == 3, "the control: steps added that still fit are read"
    read.clear()
    monkeypatch.setenv("ASHFALL_SAVES_ROOT", str(tmp_path / "fresh"))
    assert not run(known + 3) and read == []
    assert f"event=chapter_saves.undercounted part=readings-test chapter=eight table={known} heavy={known + 3}" in capsys.readouterr().err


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
    assert any(last in chapter_saves.chapters_of(frozenset({part})) for part in chapter_saves.LINKS), "a link writes it"
    assert {f.name for f in chapter_saves.unread_files()} == {f"{last}-{n}.pickle.xz" for n in UNREAD[last]}


def test_prune_keeps_the_pieces_a_link_hands_to_the_next(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """A chapter played in pieces leaves its state under pieces/ for the next link; --prune runs between the write and the
    upload, so it keeps that directory (publish-ends removes it before the cache is saved)."""
    monkeypatch.setenv("ASHFALL_SAVES_ROOT", str(tmp_path))
    piece = chapter_saves.piece_path("eight", "typical", 1, 2)
    chapter_saves.put(piece, b"x")
    assert piece.parent.parent == tmp_path and piece.parent.name == chapter_saves.PIECES
    assert ends.key("eight") in piece.name and piece.name.endswith("-1of2.pickle.xz")
    assert chapter_saves.prune(tmp_path) == [] and piece.exists()
