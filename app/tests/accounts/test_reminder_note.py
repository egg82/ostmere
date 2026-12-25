"""SC79's one note about reminders, over real HTTP and a real Postgres: an account that has seen a mention, or has a notification on for
any of its browsers, is not sent it, on screen or in the Book. Nothing is sent to any push service."""
from dataclasses import replace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.records import Screen, Slot
from tests.game_client import GameClient
from tests.saves.towns.conftest import GAME, NO, SHOWN, Town
from tests.story.small import line

NOTE = "screen_reminders"
NOTED = replace(GAME, lines={**GAME.lines, Slot.SCREEN: (line(NOTE, Slot.SCREEN),)}, line_ids=GAME.line_ids | {NOTE},
                screens=(*GAME.screens, Screen("screen", "reminders_mention", ALWAYS, {"beside": {"part": "settings"}, "lines": (NOTE,)}),
                         Screen("ui-words", "heading:notes", ALWAYS, {"kind": "heading", "text": "the notes"})))


@pytest.fixture
def town(game: GameClient) -> Town:
    return Town(game)


def _on(page: TestClient, **kinds: Any) -> None:
    """A browser turns a notification on, by the settings' own route."""
    sent = {"endpoint": "https://fcm.googleapis.com/fcm/send/made-up", "p256dh": "B" * 87, "auth": "a" * 22, "tz": "UTC",
            "after_hours": None, "send_from_hour": 9, "send_until_hour": 21, "hands_free": False, "story": False, **kinds}
    r = page.put("/api/reminders", json=sent)
    assert r.status_code == 200, r.text


def _seen(town: Town) -> tuple[list[dict[str, Any]], list[str]]:
    """The notes beside the settings that the view has, and the note lines of the Book."""
    view = town.open()["view"]
    book = town.client.post("/api/town/book")
    assert book.status_code == 200, book.text
    pages = [page for part in book.json()["chapters"] if part["part"] == "notes" for page in part["pages"]]
    return ([n for n in view["notes"] if n["beside"] == {"to": "part", "id": "settings"}],
            [x["line"] for page in pages for x in page["lines"]])


def _noted(town: Town) -> None:
    town.serve(catalogue=NOTED)
    town.begin()
    town.act(SHOWN, 0)
    town.act(NO, 1)


def test_an_account_with_neither_is_sent_the_note(town: Town):
    _noted(town)
    notes, booked = _seen(town)
    assert [n["line"] for n in notes] == [NOTE] and booked == [NOTE]


def test_one_that_has_seen_a_mention_is_not(town: Town):
    _noted(town)
    r = town.client.put("/api/me/presentation", json={"reminder_mentioned": True})
    assert r.status_code == 200, r.text
    assert _seen(town) == ([], [])


@pytest.mark.parametrize("kind", [{"after_hours": 24}, {"hands_free": True}, {"story": True}])
def test_one_with_any_kind_on_is_not(town: Town, kind: dict[str, Any]):
    _noted(town)
    _on(town.client, **kind)
    assert _seen(town) == ([], [])


def test_another_accounts_notification_is_not_this_ones(town: Town):
    _noted(town)
    other = TestClient(town.game.app, base_url=str(town.client.base_url), headers=dict(town.client.headers))
    assert other.post("/api/town", json={"second_of_day": 0}).status_code == 200
    _on(other, after_hours=24)
    assert [n["line"] for n in _seen(town)[0]] == [NOTE]
