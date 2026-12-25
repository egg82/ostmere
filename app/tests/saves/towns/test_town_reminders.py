"""PUT and DELETE /api/reminders (contract/account/reminders.txt, "Reminders") for a player of the new game, whose page picks the
absence reminder alone."""
import pytest

from tests.reminders.wire import PUSH, WINDOW, on, rows
from tests.saves.towns.conftest import EVENING, Town


def with_a_town(town: Town) -> None:
    """An account whose only game is a town."""
    assert town.client.post("/api/town", json=EVENING).status_code == 200
    assert town.client.get("/api/me").json()["saves"] == []


def test_an_account_with_only_a_town_turns_reminders_on_reads_them_and_turns_them_off(town: Town):
    with_a_town(town)
    assert town.client.put("/api/reminders", json=on(window=None)).status_code == 404
    picked = WINDOW | {"hands_free": False, "story": False}
    assert town.client.put("/api/reminders", json=on()).json() == picked
    assert town.client.put("/api/reminders", json=on(window=None)).json() == picked
    assert town.client.request("DELETE", "/api/reminders", json={"endpoint": PUSH + "one"}).status_code == 204
    assert rows(town.game) == []


@pytest.mark.parametrize("kinds", [{"hands_free": True, "story": False}, {"hands_free": False, "story": True}, {"hands_free": True, "story": True}])
def test_the_absence_reminder_picked_alone_leaves_the_other_kinds_as_they_were(town: Town, kinds: dict[str, bool]):
    with_a_town(town)
    assert town.client.put("/api/reminders", json=on(window=WINDOW | {"after_hours": None} | kinds)).status_code == 200
    for picked in (WINDOW, WINDOW | {"after_hours": 72}, WINDOW | {"hands_free": None, "story": None}):
        r = town.client.put("/api/reminders", json=on(window=picked))
        assert r.status_code == 200 and r.json() == WINDOW | picked | kinds, r.text
    [row] = rows(town.game)
    assert (row["after_hours"], row["hands_free"], row["story"]) == (24, kinds["hands_free"], kinds["story"])
