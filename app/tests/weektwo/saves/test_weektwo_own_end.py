"""A week-two chapter's play is its own saved end where one is saved under today's key for that route at seed 0
(routes.own_end), and is played on from the end before it otherwise; each says which in its log line. Saved ends are
stand-ins here: the path taken is the subject, not the play."""
import json
from pathlib import Path

import pytest

from tests.weektwo import ends, keys, routes

SAVED_END, REPLAYED = object(), object()


def _saved_end(chapter: str, name: str) -> object:
    return SAVED_END


def _replayed(chapter: str, name: str, seed: int = 0) -> object:
    return REPLAYED


@pytest.fixture
def saves(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An empty saves root, with the two ways a play is had stubbed: the path taken is what each test reads."""
    monkeypatch.setenv("ASHFALL_SAVES_ROOT", str(tmp_path))
    monkeypatch.delenv(ends.BASE_KEYS, raising=False)
    monkeypatch.setattr(routes, "saved_end", _saved_end)
    monkeypatch.setattr(routes, "replayed", _replayed)
    return tmp_path


def save(chapter: str, name: str) -> None:
    ends.golden(chapter).mkdir(parents=True, exist_ok=True)
    ends.manifest(chapter).write_text(ends.manifest_json(chapter))
    ends.player_path(chapter, name).write_bytes(b"")


def play(chapter: str, name: str, seed: int = 0) -> object:
    routes.hidden_play_in = None   # nothing is played in the body: the stubs stand in for both ways (conftest resets it)
    return routes.from_saved.__wrapped__(chapter, name, seed)


def test_a_route_saved_under_todays_key_reads_its_end_and_says_so(saves: Path, capsys: pytest.CaptureFixture[str]):
    save("thirtynine", "sharp")
    assert play("thirtynine", "sharp") is SAVED_END
    assert "chapter=thirtynine route=sharp seed=0 from=saved" in capsys.readouterr().out


def test_with_no_saved_end_the_chapter_is_played_and_says_so(saves: Path, capsys: pytest.CaptureFixture[str]):
    assert play("thirtynine", "sharp") is REPLAYED
    assert "chapter=thirtynine route=sharp seed=0 from=played" in capsys.readouterr().out


def test_another_seed_or_a_route_not_saved_there_is_played(saves: Path):
    save("thirtynine", "sharp")
    save("thirtynine", "evenings")
    assert "evenings" not in routes.SAVED["thirtynine"]
    assert play("thirtynine", "sharp", seed=1) is REPLAYED
    assert play("thirtynine", "evenings") is REPLAYED


def test_an_end_under_a_bases_key_is_played_on_not_read(saves: Path, monkeypatch: pytest.MonkeyPatch):
    base = saves / "base-keys.json"
    base.write_text(json.dumps({"thirtynine": "0" * 16}))
    monkeypatch.setenv(ends.BASE_KEYS, str(base))
    assert ends.key("thirtynine") != keys.key("thirtynine")
    save("thirtynine", "sharp")
    assert play("thirtynine", "sharp") is REPLAYED


def test_the_newest_chapters_unread_end_is_read_under_todays_key_and_played_without_one(
        saves: Path, monkeypatch: pytest.MonkeyPatch):
    """Its route's last link writes it or holds a kept one to its play (tools/chapter_saves.py `recheck`), as a link does."""
    newest = keys.ORDER[-1]
    name = routes.UNREAD[newest][0]
    assert play(newest, name) is REPLAYED
    save(newest, name)
    assert play(newest, name) is SAVED_END
    base = saves / "base-keys.json"
    base.write_text(json.dumps({newest: "0" * 16}))
    monkeypatch.setenv(ends.BASE_KEYS, str(base))
    assert play(newest, name) is REPLAYED
