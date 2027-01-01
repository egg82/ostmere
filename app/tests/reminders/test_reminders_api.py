"""PUT and DELETE /api/reminders (contract/account/reminders.txt, "Reminders") through the app, on a database of the test's own."""
import pytest

from ashfall_app.accounts import sessions
from tests.game_client import GameClient
from tests.reminders.wire import OFF, PUSH, WINDOW, on, rows


def test_put_turns_reminders_on_and_answers_the_window(game: GameClient):
    game.begin()
    r = game.client.put("/api/reminders", json=on())
    assert r.status_code == 200, r.text
    assert r.json() == WINDOW | OFF
    assert r.headers["cache-control"] == "no-store"
    [row] = rows(game)
    assert (row["endpoint"], row["tz"], row["after_hours"], row["send_from_hour"], row["send_until_hour"]) == (
        PUSH + "one", "Europe/Paris", 24, 9, 21)


def test_a_second_put_changes_the_window_and_keeps_one_row(game: GameClient):
    game.begin()
    game.client.put("/api/reminders", json=on())
    wraps = {"after_hours": 168, "send_from_hour": 22, "send_until_hour": 7}
    assert game.client.put("/api/reminders", json=on(window=wraps)).json() == wraps | OFF
    assert [(x["after_hours"], x["send_from_hour"], x["send_until_hour"]) for x in rows(game)] == [(168, 22, 7)]


def test_a_put_without_a_window_refreshes_keys_and_answers_the_stored_window(game: GameClient):
    game.begin()
    game.client.put("/api/reminders", json=on())
    fresh = on(window=None, tz="America/New_York") | {"p256dh": "BNew-key"}
    r = game.client.put("/api/reminders", json=fresh)
    assert r.status_code == 200, r.text
    assert r.json() == WINDOW | OFF
    [row] = rows(game)
    assert (row["p256dh"], row["tz"]) == ("BNew-key", "America/New_York")


def test_a_put_without_a_window_for_a_browser_not_on_is_404_and_stores_nothing(game: GameClient):
    game.begin()
    r = game.client.put("/api/reminders", json=on(window=None))
    assert r.status_code == 404 and r.json()["code"] == "not_found"
    assert rows(game) == []


def test_a_refresh_moves_the_row_to_the_account_the_browser_now_holds(game: GameClient):
    game.begin()
    game.client.put("/api/reminders", json=on())
    [was] = rows(game)
    other = game.stranger()
    assert other.post("/api/saves").status_code == 200
    assert other.put("/api/reminders", json=on(window=None)).status_code == 200
    [now] = rows(game)
    assert now["account_id"] != was["account_id"]


def test_an_account_keeps_only_its_newest_browsers(game: GameClient, monkeypatch: pytest.MonkeyPatch):
    game.begin()
    monkeypatch.setattr(sessions, "PER_ACCOUNT", 2)
    other = game.stranger()
    assert other.post("/api/saves").status_code == 200
    assert other.put("/api/reminders", json=on(PUSH + "other")).status_code == 200
    for name in ("one", "two", "three"):
        assert game.client.put("/api/reminders", json=on(PUSH + name)).status_code == 200
    assert [r["endpoint"] for r in rows(game)] == [PUSH + "other", PUSH + "two", PUSH + "three"]
    assert game.client.put("/api/reminders", json=on(PUSH + "other", window=None)).status_code == 200   # moves here
    assert [r["endpoint"] for r in rows(game)] == [PUSH + "other", PUSH + "three"]


def test_put_refuses_what_does_not_fit(game: GameClient):
    game.begin()
    refused = [
        on(endpoint="https://example.com/push"),
        on(endpoint="http://fcm.googleapis.com/fcm/send/x"),
        on(tz="Mars/Olympus"),
        on(window=WINDOW | {"after_hours": 5}),
        on(window=WINDOW | {"send_until_hour": 24}),
        on() | {"surprise": 1},
        on(window=None) | {"hands_free": False},
    ]
    for body in refused:
        r = game.client.put("/api/reminders", json=body)
        assert r.status_code == 422 and r.json()["code"] == "invalid_decision", (body, r.text)
    assert rows(game) == []


def test_put_without_an_account_is_401(game: GameClient):
    r = game.stranger().put("/api/reminders", json=on())
    assert r.status_code == 401 and r.json()["code"] == "no_account"


def test_delete_turns_reminders_off(game: GameClient):
    game.begin()
    game.client.put("/api/reminders", json=on())
    r = game.client.request("DELETE", "/api/reminders", json={"endpoint": PUSH + "one"})
    assert r.status_code == 204, r.text
    assert rows(game) == []
    assert game.client.request("DELETE", "/api/reminders", json={"endpoint": PUSH + "one"}).status_code == 204


def test_delete_leaves_another_accounts_row(game: GameClient):
    game.begin()
    game.client.put("/api/reminders", json=on())
    other = game.stranger()
    assert other.post("/api/saves").status_code == 200
    assert other.request("DELETE", "/api/reminders", json={"endpoint": PUSH + "one"}).status_code == 204
    assert len(rows(game)) == 1


def test_the_endpoint_is_never_logged(game: GameClient, capsys: pytest.CaptureFixture[str]):
    game.begin()
    game.client.put("/api/reminders", json=on())
    game.client.request("DELETE", "/api/reminders", json={"endpoint": PUSH + "one"})
    out = capsys.readouterr()
    assert "reminder.kept" in out.out + out.err
    assert PUSH not in out.out + out.err and "BPk-key" not in out.out + out.err


NOTICE_ONLY = {"after_hours": None, "send_from_hour": 22, "send_until_hour": 7}


def test_the_hands_free_notice_can_be_on_with_the_absence_reminder_off(game: GameClient):
    game.begin()
    r = game.client.put("/api/reminders", json=on(window=NOTICE_ONLY) | {"hands_free": True})
    assert r.status_code == 200, r.text
    assert r.json() == NOTICE_ONLY | OFF | {"hands_free": True}
    [row] = rows(game)
    assert (row["after_hours"], row["hands_free"], row["send_from_hour"], row["send_until_hour"]) == (None, True, 22, 7)
    assert game.client.put("/api/reminders", json=on(window=None)).json() == NOTICE_ONLY | OFF | {"hands_free": True}


def test_one_window_serves_both_kinds_and_the_last_one_sent_stands(game: GameClient):
    game.begin()
    wraps = {"after_hours": 72, "send_from_hour": 22, "send_until_hour": 7}
    both = game.client.put("/api/reminders", json=on(window=wraps) | {"hands_free": True}).json()
    assert both == wraps | OFF | {"hands_free": True}
    later = NOTICE_ONLY | {"send_from_hour": 6, "send_until_hour": 6, "hands_free": True}
    assert game.client.put("/api/reminders", json=on(window=later)).json() == OFF | later
    [row] = rows(game)
    assert (row["after_hours"], row["send_from_hour"], row["send_until_hour"]) == (None, 6, 6)
    alone = game.client.put("/api/reminders", json=on(window=wraps) | {"hands_free": False}).json()
    assert alone == wraps | OFF


def test_a_put_that_names_hours_apart_or_turns_nothing_on_is_refused(game: GameClient):
    game.begin()
    refused = [
        on(window={"after_hours": 24, "send_from_hour": 9}),
        on(window={"send_from_hour": 9, "send_until_hour": 21}),
        on(window=NOTICE_ONLY) | {"hands_free": False},
        on(window=None) | {"hands_free": True},
        on(window=NOTICE_ONLY) | OFF,
    ]
    for body in refused:
        r = game.client.put("/api/reminders", json=body)
        assert r.status_code == 422 and r.json()["code"] == "invalid_decision", (body, r.text)
    assert rows(game) == []


def test_the_story_notice_can_be_on_alone_and_is_kept_with_the_other_kinds(game: GameClient):
    game.begin()
    only = {"send_from_hour": 8, "send_until_hour": 20}
    r = game.client.put("/api/reminders", json=on(window=only | {"story": True}))
    assert r.status_code == 200 and r.json() == only | OFF | {"after_hours": None, "story": True}
    [row] = rows(game)
    assert (row["after_hours"], row["hands_free"], row["story"]) == (None, False, True)
    assert game.client.put("/api/reminders", json=on(window=None)).json()["story"] is True
    both = game.client.put("/api/reminders", json=on(window=only | {"story": True, "hands_free": True})).json()
    assert both["story"] is True and both["hands_free"] is True
    assert game.client.put("/api/reminders", json=on(window=only | {"story": False})).status_code == 422


@pytest.mark.parametrize("kind", ["trip", "project", "needs"])
def test_a_kind_of_the_new_game_can_be_on_alone_and_a_page_that_does_not_name_it_leaves_it(game: GameClient, kind: str):
    game.begin()
    alone = game.client.put("/api/reminders", json=on(window=NOTICE_ONLY) | OFF | {kind: True})
    assert alone.status_code == 200 and alone.json() == NOTICE_ONLY | OFF | {kind: True}, alone.text
    older = on() | {"hands_free": False, "story": False}
    assert game.client.put("/api/reminders", json=older).json() == WINDOW | OFF | {kind: True}
