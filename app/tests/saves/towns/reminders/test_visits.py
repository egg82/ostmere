"""A town's visits for the reminders (db/reminders.py `visit`): a player who opens their town or acts in it is stamped by the
statement that stores the town, and is reminded once after the absence they picked and never while they play."""
from collections.abc import Callable, Iterator, Mapping
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import event

from ashfall_app.reminders.run import run
from ashfall_app.reminders.sender import Delivery
from tests.reminders.wire import on, rows, visited
from tests.saves.towns.conftest import EVENING, NO, SHOWN, YES, Town

ANY_HOUR = {"after_hours": 24, "send_from_hour": 0, "send_until_hour": 0}


class Sent:
    """A sender that keeps what it was given and sends nothing."""

    def __init__(self) -> None:
        self.endpoints: list[str] = []

    def send(self, endpoint: str, p256dh: str, auth: str, payload: Mapping[str, str]) -> Delivery:
        self.endpoints.append(endpoint)
        return Delivery("ok")


@pytest.fixture
def statements(town: Town) -> Iterator[list[str]]:
    seen: list[str] = []

    def executed(_conn: Any, _cursor: Any, statement: str, *_: Any) -> None:
        seen.append(statement)

    event.listen(town.engine, "before_cursor_execute", executed)
    yield seen
    event.remove(town.engine, "before_cursor_execute", executed)


def reminded(town: Town) -> bool:
    sender = Sent()
    run(town.engine, sender, town.game.clock)
    return len(sender.endpoints) > 0


def device(town: Town) -> None:
    """A town that has been opened, and a browser of its account with the absence reminder on at a day."""
    town.begin()
    town.open()
    r = town.client.put("/api/reminders", json=on(window=ANY_HOUR))
    assert r.status_code == 200, r.text


def opened(town: Town) -> None:
    town.open(arriving=False)


def acted(town: Town) -> None:
    after = town.save().actions
    assert town.act([SHOWN, NO][after], after)["view"]["actions"] == after + 1


def begun_again(town: Town) -> None:
    assert town.post("", EVENING).status_code == 200


@pytest.mark.parametrize("plays", [opened, acted, begun_again])
def test_a_player_in_their_town_is_reminded_only_after_the_absence_they_picked_and_once(town: Town, plays: Callable[[Town], None]):
    device(town)
    town.game.clock.tick(hours=23)
    plays(town)
    town.game.clock.tick(hours=23)
    assert not reminded(town), "46 hours after the reminder was turned on and 23 after they played"
    town.game.clock.tick(hours=2)
    assert reminded(town)
    town.game.clock.tick(hours=48)
    assert not reminded(town), "one for an absence"
    opened(town)
    town.game.clock.tick(hours=25)
    assert reminded(town), "and one for the next"


def test_a_visit_is_stamped_at_most_once_in_ten_minutes(town: Town):
    device(town)
    t0 = visited(town.game)
    town.game.clock.tick(minutes=9)
    opened(town)
    acted(town)
    assert visited(town.game) == t0
    town.game.clock.tick(minutes=2)
    acted(town)
    assert visited(town.game) == t0 + timedelta(minutes=11)


def test_what_no_player_did_is_no_visit(town: Town):
    """The front page's line, a preview, the Book, a party asked about and what the page says was on screen."""
    device(town)
    t0 = visited(town.game)
    town.game.clock.tick(minutes=11)
    got = [town.client.get("/api/town/glance"), town.post("/preview", {"after": 0, "trying": [SHOWN]}), town.client.post("/api/town/book")]
    assert [r.status_code for r in got] == [200, 200, 200], [r.text for r in got]
    rev = town.row()[0]
    town.reads({"view": {"home": [], "ended": [], "talk": []}})
    look = {"card_ids": [], "question_ids": ["ask"], "page_ids": ["town"], "note_ids": [], "other_ids": [], "talk_ids": []}
    assert town.post("/look", look).status_code == 204
    assert town.row()[0] > rev, "a look that stored something"
    assert visited(town.game) == t0


def test_another_accounts_town_stamps_nothing_here(town: Town):
    device(town)
    t0 = visited(town.game)
    town.game.clock.tick(minutes=11)
    other = town.game.stranger()
    assert town.post("", EVENING, other).status_code == 200
    assert town.post("/open", {"arriving": True}, other).status_code == 200
    assert visited(town.game) == t0


@pytest.mark.parametrize("play", [opened, acted])
def test_the_stamp_rides_the_statement_that_stores_the_town(town: Town, statements: list[str], play: Callable[[Town], None]):
    device(town)
    t0 = visited(town.game)
    town.game.clock.tick(minutes=11)
    statements.clear()
    play(town)
    sent = list(statements)
    assert visited(town.game) == t0 + timedelta(minutes=11)
    [stamp] = [s for s in sent if "reminder_devices" in s]
    assert [s for s in sent if "UPDATE towns" in s] == [stamp]


def test_a_stale_action_stores_nothing_and_stamps_nothing(town: Town):
    """The page opens the town every minute at most while it is on screen, so a refusal asks for no write of its own."""
    device(town)
    acted(town)
    acted(town)
    t0, row = visited(town.game), town.row()
    town.game.clock.tick(minutes=11)
    assert town.act(YES, 1)["why"] == "stale"
    assert (visited(town.game), town.row()) == (t0, row)
    assert len(rows(town.game)) == 1
