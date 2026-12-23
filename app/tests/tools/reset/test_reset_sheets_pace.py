"""How players come back: the regulars, a random player's visits, what a change of the reader walks again, and the return."""
from __future__ import annotations

import copy
import shutil
from pathlib import Path

import pytest
import sheet_regulars as regulars
import sheet_walk as walk
from sheet_model import Run, Sheet
from sheet_play import Table

from tests.tools.reset.test_reset_sheets import JOB, SHEETS, only_scenes, play, scene, without, words


def test_a_regular_reaches_the_end_or_is_told_where_they_stick() -> None:
    first = only_scenes(scene("near", "away<3"))
    first.head = {**first.head, "ends": "seen:near"}
    second = Sheet("i-2", {**first.head, "opens": "always", "ends": "always"}, {k: [] for k in first.records})
    never = "never sees the end of i-1"
    wants = {1: "reaches the end of i-2", 3: never, 7: never, 30: never}
    assert regulars.report([first, second], 2) == [
        f"somebody who looks in every {gap} day(s) {want}" for gap, want in wants.items() for _ in range(2)]


@pytest.mark.parametrize(("says", "visits"), [([None], 30), ([7], 7), ([45], 45), ([7, None], 37)])
def test_a_random_player_gets_the_visits_the_stretches_say(says: list[int | None], visits: int, monkeypatch: pytest.MonkeyPatch) -> None:
    made: list[int] = []

    class Counted(Table):
        def visit(self, order: list[str], away: int = 0) -> str:
            made.append(away)
            return super().visit(order, away)

    monkeypatch.setattr(walk, "Table", Counted)
    sheets: list[Sheet] = []
    for n, said in enumerate(says, 1):
        sheet = copy.deepcopy(SHEETS[0])
        sheet.id = f"i-{n}"
        sheet.head = {k: v for k, v in sheet.head.items() if k != "visits"} | {"ends": "seen:never"}
        if said is not None:
            sheet.head["visits"] = said
        if n > 1:
            sheet.records = {k: [] for k in sheet.records}
        sheets.append(sheet)
    walk.walk(sheets, 0)
    assert len(made) == visits


def test_a_change_to_the_reader_walks_every_act_again(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    reader = tmp_path / "reader"
    shutil.copytree(Path(walk.__file__).parent, reader, ignore=shutil.ignore_patterns("__pycache__"))
    monkeypatch.setattr(walk, "__file__", str(reader / "sheet_walk.py"))
    walked: list[int] = []
    real = walk.walk

    def counted(sheets: list[Sheet], seed: int, run: Run | None = None, act: list[Sheet] | None = None) -> Run:
        walked.append(seed)
        return real(sheets, seed, run, act)

    monkeypatch.setattr(walk, "walk", counted)
    walk.coverage(SHEETS, 4, tmp_path / "cache")
    walk.coverage(SHEETS, 4, tmp_path / "cache")
    assert len(walked) == 4
    with (reader / "sheet_words.py").open("a", encoding="utf-8") as f:
        f.write("# changed\n")
    walk.coverage(SHEETS, 4, tmp_path / "cache")
    assert len(walked) == 8


def waiting_scenes() -> Sheet:
    sheet = only_scenes(*(scene(f"s{n}") for n in range(12)))
    without(sheet, "return")
    sheet["lines"].append(words("home", "return"))
    return sheet


def test_a_scene_waits_when_an_earlier_one_of_the_visit_ends_its_when() -> None:
    sheet = only_scenes(scene("leaves", "!seen:back", sets={"o_stay": "room"}), scene("talks", "o_stay!=room"), scene("back", "seen:leaves", sets={"o_stay": None}))
    run = Run()
    play(run, [], sheets=[sheet])
    assert run.seen == ["leaves"]
    play(run, [], sheets=[sheet])
    assert run.seen == ["leaves", "back"]
    play(run, [], sheets=[sheet])
    assert run.seen == ["leaves", "back", "talks"]


def test_only_the_first_return_in_a_row_is_just_back_and_every_one_brings_the_coming_home_scene() -> None:
    run, sheet = Run(), waiting_scenes()
    visits: list[tuple[object, int, bool]] = []
    for away in (3, 3, 3, 2, 3):
        before = len(run.seen)
        page = play(run, [], away, [sheet])
        visits.append((run.states["just_back"], len(run.seen) - before, "Now home speaks." in page))
    assert visits == [(True, 1, True), (False, 3, True), (False, 3, True), (False, 3, False), (True, 1, True)]


@pytest.mark.parametrize(("before", "met"), [(0, ["brought"]), (3, ["brought", "a", "b", "c"])])
def test_the_one_scene_of_somebody_just_back_is_a_finished_cards(before: int, met: list[str]) -> None:
    sheet = only_scenes(scene("a"), scene("b"), scene("c"), scene("d"), scene("brought", lands=f"card:{JOB}"))
    run = Run(states={"away": before}, stages={JOB: sheet["play"][0]["stages"]})
    play(run, [], 3, [sheet])
    assert sorted(run.seen, key=met.index) == met


@pytest.mark.parametrize(("gaps", "turns_on"), [((1, 1, 1, 1), 3), ((2, 3, 1), 5), ((2, 1, 5), 3), ((5, 1), 6), ((5, 5), 10), ((1, 1, 40), 42)])
def test_a_season_turns_only_after_a_visit_on_the_last_day_of_its_count(gaps: tuple[int, ...], turns_on: int) -> None:
    sheet, run = only_scenes(scene("told"), scene("turns", "sign:told>=3")), Run()
    play(run, [], 0, [sheet])
    told = run.at["told"][0]
    for gap in gaps:
        play(run, [], gap, [sheet])
    assert run.at["turns"][0] - told == turns_on


def test_a_line_of_talk_is_said_once_whichever_version_it_was_and_each_stretch_has_its_own() -> None:
    first, second = only_scenes(), only_scenes()
    second.id = "i-2"
    for sheet, when, text in ((first, "away<1", "First."), (first, "away>=2", "First, reworded."), (second, "away>=1", "Second."), (second, "always", "")):
        name = f"{sheet.id} {when}"
        sheet["lines"].append(words(name, "journal", "journal") | {"id": name, "seq": 900, "when": when, "text": text, "silent": True})
    run = Run()
    pages = [play(run, [], away, [first, second]) for away in (0, 1, 2)]
    assert [[x in page for x in ("First.", "First, reworded.", "Second.")] for page in pages] == [
        [True, False, False], [False, False, True], [False, False, False]]


def test_a_line_with_no_words_that_sets_something_is_said_and_sets_it() -> None:
    sheet = only_scenes()
    sheet["states"].append({"id": "noted", "kind": "flag", "about": "x"})
    sheet["lines"].append(words("quiet", "journal", "journal") | {"id": "quiet", "seq": 900, "text": "", "silent": True, "sets": {"noted": True}})
    run = Run()
    play(run, [], sheets=[sheet])
    assert run.states["noted"] is True and run.said.count("quiet") == 1
