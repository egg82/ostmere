"""A link of a route's chain plays each end it keeps again and holds it to the end saved (tools/chapter_saves.py
`recheck`) under RECHECK, as the nightly runs: the week-two tests read a kept end as the chapter's play
(tests/weektwo/routes.py `own_end`). A difference fails the part where it is, logged `same=0`; an end written fresh is
not compared. Without RECHECK, as a pull request's full run, a kept end is not played, nor any piece of it: only loaded
where the next chapter plays on from it. Players and plays are stand-ins: the comparison and the path taken are the
subject."""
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

    def play_on(p: Played, laters: str, until: int | None = None, resume: bool = False) -> Played:
        state["played"].append(laters)
        state.setdefault("plays", []).append((laters, until, resume))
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


def test_a_chapter_in_pieces_hands_its_state_to_the_next_link_and_its_end_is_written_once(
        link: dict[str, Any], monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    """The first piece plays to its boundary and leaves its state, not an end; the next link loads that state, plays on
    from it (resume: no visit re-entered) to the chapter's end and writes or rechecks that end as a whole chapter's."""
    monkeypatch.setenv("ASHFALL_SAVES_ROOT", str(tmp_path))
    first = Link("sharp-1", "sharp", ("eight",), 1, "", 0, ((1, 2),))
    second = Link("sharp-2", "sharp", ("eight", "nine"), 2, "sharp-1", 0, ((2, 2), (1, 1)))
    monkeypatch.setattr(chapter_saves, "LINKS", {first.part: first, second.part: second})
    link["fresh"] = {"eight", "nine"}

    def boundary(p: Played, laters: str, i: int, n: int) -> int | None:
        return None if i == n else 100 * i

    def dump(p: Played) -> bytes:
        return p.chapter.encode()

    def load_from(path: Path, laters: str) -> Played:
        return Played(f"{path.read_text()}-state")

    monkeypatch.setattr(chapter_saves, "boundary", boundary)
    monkeypatch.setattr(chapter_saves.ends, "dump", dump)
    monkeypatch.setattr(chapter_saves.ends, "load_from", load_from)
    chapter_saves.put(chapter_saves.ends.days_path("week1", "sharp"), '{"days": []}\n')
    assert chapter_saves.write_link("sharp-1")
    assert link["plays"] == [("eight", 100, False)] and link["written"] == []
    assert chapter_saves.piece_path("eight", "sharp", 1, 2).read_text() == "eight"
    assert "event=chapter_saves.piece chapter=eight route=sharp piece=1 of=2 cpu_s=" in capsys.readouterr().out
    link["plays"].clear()
    assert chapter_saves.write_link("sharp-2")
    assert link["plays"] == [("eight", None, True), ("nine", None, False)] and link["written"] == ["eight", "nine"]


def test_pieces_of_one_chapter_in_one_link_play_on_in_memory(link: dict[str, Any], monkeypatch: pytest.MonkeyPatch,
                                                             tmp_path: Path):
    monkeypatch.setenv("ASHFALL_SAVES_ROOT", str(tmp_path))
    both = Link("sharp-1", "sharp", ("eight", "eight"), 1, "", 0, ((1, 2), (2, 2)))
    monkeypatch.setattr(chapter_saves, "LINKS", {both.part: both})
    link["fresh"] = {"eight"}

    def boundary(p: Played, laters: str, i: int, n: int) -> int | None:
        return None if i == n else 7

    def dump(p: Played) -> bytes:
        return b"state"

    monkeypatch.setattr(chapter_saves, "boundary", boundary)
    monkeypatch.setattr(chapter_saves.ends, "dump", dump)
    assert chapter_saves.write_link("sharp-1")
    assert link["plays"] == [("eight", 7, False), ("eight", None, True)] and link["written"] == ["eight"]
    assert not chapter_saves.piece_path("eight", "sharp", 1, 2).exists(), "no state to hand on within one link"


def test_without_recheck_a_kept_end_in_pieces_plays_no_piece_and_the_next_chapter_plays_on_from_it(
        link: dict[str, Any], monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """The skip covers every piece of a kept end, so no link leaves state for one; an unread end is its chain's last
    link's, so the rule holds for it too."""
    monkeypatch.delenv(chapter_saves.RECHECK)
    monkeypatch.setenv("ASHFALL_SAVES_ROOT", str(tmp_path))
    first = Link("sharp-1", "sharp", ("eight",), 1, "", 0, ((1, 2),))
    second = Link("sharp-2", "sharp", ("eight", "nine"), 2, "sharp-1", 0, ((2, 2), (1, 1)))
    monkeypatch.setattr(chapter_saves, "LINKS", {first.part: first, second.part: second})
    link["fresh"] = {"nine"}
    assert chapter_saves.write_link("sharp-1")
    assert link["played"] == [] and not chapter_saves.piece_path("eight", "sharp", 1, 2).exists()
    assert chapter_saves.write_link("sharp-2")
    assert (link["played"], link["loaded"], link["written"]) == (["nine"], ["eight"], ["nine"])
