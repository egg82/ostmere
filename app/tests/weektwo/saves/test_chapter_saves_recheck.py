"""A link of a route's chain, and the unread part, play each end they keep again and hold it to the end saved
(tools/chapter_saves.py `recheck`) under RECHECK, as the nightly runs: the week-two tests read a kept end as the chapter's
play (tests/weektwo/routes.py `own_end`). A difference fails the part where it is, logged `same=0`; an end written fresh
is not compared. Without RECHECK, as a pull request's full run, a kept end is not played: only loaded where the next
chapter plays on from it. Players and plays are stand-ins: the comparison and the path taken are the subject."""
from pathlib import Path
from typing import Any

import pytest

from tools import chapter_saves
from tools.saves_plan import Link

PART = "sharp-x"


class Played:
    """A stand-in player: the chapter it was played through and one value a play could get wrong."""

    def __init__(self, chapter: str, value: int = 0) -> None:
        self.chapter, self.value = chapter, value


@pytest.fixture
def link(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """A two-chapter link on sharp whose ends are kept unless `fresh` names them; `off` names a chapter whose play differs
    from its saved end. `written` collects the ends written."""
    state: dict[str, Any] = {"fresh": set(), "off": set(), "written": [], "loaded": [], "played": []}
    monkeypatch.setenv(chapter_saves.RECHECK, "1")
    monkeypatch.setattr(chapter_saves, "LINKS", {PART: Link(PART, "sharp", ("eight", "nine"), 1, "", 0)})

    def present(path: Path) -> bool:
        return path.name.split("-")[0] not in state["fresh"]

    def laters(chapter: str, route: str) -> str:
        return chapter

    def frozen(p: Played) -> Played:
        return p

    def load(chapter: str, route: str, laters: str) -> Played:
        state["loaded"].append(chapter)
        return Played(chapter)

    def play_on(p: Played, laters: str) -> Played:
        state["played"].append(laters)
        return Played(laters, 1 if laters in state["off"] else 0)

    def write_end(chapter: str, route: str, p: Played, started: float) -> None:
        state["written"].append(chapter)

    for module, name, stub in ((chapter_saves, "present", present), (chapter_saves, "laters", laters),
                               (chapter_saves, "frozen", frozen), (chapter_saves.ends, "load", load),
                               (chapter_saves, "play_on", play_on), (chapter_saves, "write_end", write_end)):
        monkeypatch.setattr(module, name, stub)
    return state


def test_kept_ends_that_match_their_play_pass_and_say_so(link: dict[str, Any], capsys: pytest.CaptureFixture[str]):
    assert chapter_saves.write_link(PART)
    out = capsys.readouterr().out
    assert "event=chapter_saves.recheck chapter=eight route=sharp" in out and out.count("same=1") == 2
    assert link["written"] == []


def test_a_kept_end_its_play_differs_from_fails_the_link_there(link: dict[str, Any], capsys: pytest.CaptureFixture[str]):
    link["off"] = {"eight"}
    assert not chapter_saves.write_link(PART)
    captured = capsys.readouterr()
    assert "chapter=eight route=sharp" in captured.out and "same=0" in captured.out
    assert "chapter=nine" not in captured.out, "the link stops at the first stale end"
    assert "event=chapter_saves.stale chapter=eight route=sharp differs=value" in captured.err


def test_an_end_written_fresh_is_not_compared(link: dict[str, Any], capsys: pytest.CaptureFixture[str]):
    link["fresh"] = {"nine"}
    link["off"] = {"nine"}
    assert chapter_saves.write_link(PART)
    out = capsys.readouterr().out
    assert link["written"] == ["nine"] and "chapter=nine" not in out and out.count("same=1") == 1


def test_a_stale_end_fails_the_write(link: dict[str, Any], monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("ASHFALL_SAVES_ROOT", str(tmp_path))
    monkeypatch.setattr(chapter_saves, "ALL", chapter_saves.ALL | {PART})
    link["off"] = {"nine"}
    assert chapter_saves.write(frozenset({PART})) == 1


def test_the_unread_part_holds_its_kept_ends_to_their_play_and_writes_the_rest(
        link: dict[str, Any], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    """The newest chapter's ends, which the week-two tests read as its play too (routes.own_end)."""
    monkeypatch.setattr(chapter_saves, "UNREAD", {"nine": ("sharp", "typical")})
    assert chapter_saves.write_unread()
    out = capsys.readouterr().out
    assert out.count("event=chapter_saves.recheck chapter=nine") == 2 and out.count("same=1") == 2
    link["off"] = {"nine"}
    assert not chapter_saves.write_unread()
    assert "chapter=nine route=sharp" in capsys.readouterr().out
    link["fresh"] = {"nine"}
    assert chapter_saves.write_unread()
    assert link["written"] == ["nine", "nine"] and "recheck" not in capsys.readouterr().out


def test_without_recheck_a_kept_end_is_not_played_and_the_first_new_one_plays_on_from_it(
        link: dict[str, Any], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    monkeypatch.delenv(chapter_saves.RECHECK)
    link["off"] = {"eight", "nine"}
    assert chapter_saves.write_link(PART)
    assert (link["played"], link["loaded"], link["written"]) == ([], [], [])
    assert "recheck" not in capsys.readouterr().out
    link["fresh"] = {"nine"}
    assert chapter_saves.write_link(PART)
    assert (link["played"], link["loaded"], link["written"]) == (["nine"], ["eight"], ["nine"])
    monkeypatch.setattr(chapter_saves, "UNREAD", {"nine": ("sharp",)})
    link["fresh"], link["played"], link["loaded"] = set(), [], []
    assert chapter_saves.write_unread()
    assert (link["played"], link["loaded"]) == ([], [])
