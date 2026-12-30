"""The notices of what came about in a town (reminders/five.py) beside the absence reminder (reminders/run.py), on the town's own rows:
what is told late, twice or after it was seen looks like any other notification to whoever gets it."""
import json
import threading
from collections.abc import Mapping
from pathlib import Path

from sqlalchemy import text

from ashfall_app.db import towns as rows
from ashfall_app.db.stored import town_news
from ashfall_app.reminders import five
from ashfall_app.reminders.five import run_five
from ashfall_app.reminders.run import run
from ashfall_app.reminders.sender import Delivery
from ashfall_app.saves.towns import ahead
from ashfall_app.saves.towns.service import written
from tests.reminders.wire import on
from tests.saves.towns.conftest import GAME, Town

AWAY = "away"
KIND_OF = {line: kind for kind, pool in json.loads(Path(five.__file__).with_name("five_lines.json").read_text()).items() for line in pool}


class Phone:
    """What a device was sent, by minutes since it was turned on. Nothing leaves."""

    def __init__(self, town: Town, after_hours: int | None = 12, window: tuple[int, int] = (0, 0)) -> None:
        self.town, self.got = town, list[tuple[int, str]]()
        town.begin()
        town.open()
        pick = {"after_hours": after_hours, "send_from_hour": window[0], "send_until_hour": window[1], "hands_free": True, "story": True}
        assert town.client.put("/api/reminders", json=on(window=pick, tz="UTC")).status_code == 200
        with town.engine.begin() as conn:
            conn.execute(text("UPDATE reminder_devices SET trip = true, project = true, needs = true"))
        self.on_at = town.game.clock()

    def send(self, endpoint: str, p256dh: str, auth: str, payload: Mapping[str, str]) -> Delivery:
        self.got.append((self.minute(), KIND_OF.get(payload["body"], AWAY)))
        return Delivery("ok")

    def minute(self) -> int:
        return int((self.town.game.clock() - self.on_at).total_seconds() // 60)

    def came(self, *what: str, over: tuple[str, ...] = ()) -> None:
        """As the job that plays towns ahead notes it."""
        self.town.game.clock.tick(minutes=1)
        with self.town.engine.begin() as conn:
            [(account, visit)] = conn.execute(text("SELECT account_id, written_at FROM towns")).all()
            town_news.note(conn, account, visit, self.town.game.clock(), what, over)

    def until(self, minute: int) -> list[tuple[int, str]]:
        """The job, once a minute; what came meanwhile."""
        self.got.clear()
        while self.minute() < minute:
            self.town.game.clock.tick(minutes=1)
            run_five(self.town.engine, self, self.town.game.clock)
            run(self.town.engine, self, self.town.game.clock)
        return list(self.got)


def test_each_kind_goes_once_an_absence_an_hour_apart_and_all_due_at_once_as_one(town: Town) -> None:
    phone = Phone(town, after_hours=None)
    town.game.clock.tick(minutes=10)
    phone.came("hungry", "trip", "hands")
    assert phone.until(68) == [], "a visit's stamp may be ten minutes old, so an hour is told from ten minutes on"
    phone.came(over=("hungry",))
    assert phone.until(80) == [(70, "trip")], "one, for the hands too"
    phone.came("project", "hungry", "hands")
    assert phone.until(300) == [(130, "project")]
    phone.came("story", "cold")
    assert phone.until(400) == [(302, "story")], "cold is a need, and needs went with the project"
    town.open(arriving=False)
    phone.came("cold")
    assert phone.until(600) == [(470, "needs")], "a visit arms them all again"


def test_the_absence_reminder_and_the_five_wait_an_hour_for_each_other(town: Town) -> None:
    phone = Phone(town)
    town.game.clock.tick(minutes=11 * 60 + 30)
    phone.came("story")
    assert phone.until(12 * 60 + 40) == [(692, "story"), (752, AWAY)], "it was due at 720"
    town.open(arriving=False)
    town.game.clock.tick(minutes=12 * 60)
    assert phone.until(1500) == [(1481, AWAY)]
    phone.came("story")
    assert phone.until(1700) == [(1541, "story")]


def test_what_is_due_when_the_notification_times_open_comes_an_hour_apart(town: Town) -> None:
    phone = Phone(town, window=(12, 15))
    phone.came("story")
    opens = (36 - phone.on_at.hour) * 60
    town.game.clock.tick(minutes=opens - 60)
    assert phone.until(opens + 120) == [(opens, "story"), (opens + 60, AWAY)]


def test_the_job_that_plays_towns_ahead_notes_what_finished_however_little_the_town_is_behind(town: Town) -> None:
    phone = Phone(town)
    for _ in range(6):
        town.game.clock.tick(minutes=10)
        ahead.keep(town.engine, GAME, town.game.clock, 60)
    with town.engine.connect() as conn:
        assert [d.news for d in town_news.takers(conn)] == [{"project"}]
    assert phone.until(80) == [(70, "project")]


def test_a_look_keeps_the_news_and_a_visit_that_a_note_lands_under_leaves_none(town: Town) -> None:
    """The visit's delete was begun before the note was committed, so it can't see it. Nor is the visit stamped, so soon after the last."""
    phone = Phone(town)
    town.game.clock.tick(minutes=20)
    phone.came("story")
    look = {"card_ids": [], "question_ids": ["ask"], "page_ids": ["town"], "note_ids": [], "other_ids": [], "talk_ids": []}
    rev = town.row()[0]
    assert town.post("/look", look).status_code == 204 and town.row()[0] > rev
    town.game.clock.tick(minutes=1)
    with town.engine.begin() as conn:
        [(account, rev)] = conn.execute(text("SELECT account_id, rev FROM towns")).all()
        for visited in (False, True):
            assert not rows.land(conn, account, rev - 1, written(town.save()), town.game.clock(), visited=visited).stored
        assert [d.news for d in town_news.takers(conn)] == [{"story"}], "a look keeps it, and a write that lost touches nothing"
    town.open(arriving=False)
    town.game.clock.tick(minutes=6)
    save = town.save()
    with town.engine.begin() as conn:
        [(account, rev, visit)] = conn.execute(text("SELECT account_id, rev, written_at FROM towns")).all()
        assert rows.play_on(conn, account, rev, visit, written(save))
        town_news.note(conn, account, visit, town.game.clock(), {"trip"}, ())
        town.game.clock.tick(minutes=1)
        opening = threading.Thread(target=town.open, args=(False,))
        opening.start()
        while not _waits(town):
            pass
    opening.join()
    with town.engine.connect() as conn:
        assert [what for (what,) in conn.execute(text("SELECT what FROM town_news"))] == ["trip"], "the delete saw it, and this proves nothing"
        assert town_news.takers(conn) == []
    assert phone.until(11 * 60) == []


def _waits(town: Town) -> bool:
    with town.engine.connect() as conn:
        return conn.execute(text("SELECT count(*) FROM pg_locks WHERE NOT granted")).scalar_one() > 0
