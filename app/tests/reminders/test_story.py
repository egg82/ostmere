"""The story notice's pass of the reminders job (reminders/story.py): one notification per absence once a story moment
has landed unseen, a return re-arms it, and nothing is sent for a device that has it off or is outside its times."""
from collections.abc import Iterator, Mapping
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Engine

from ashfall_app import logs
from ashfall_app.db import accounts as a
from ashfall_app.db import reminders as store
from ashfall_app.db import saves as s
from ashfall_app.db.engine import open_database
from ashfall_app.reminders.sender import Delivery
from ashfall_app.reminders.story import StoryCounts, run_story
from ashfall_app.reminders.words import lines

VISIT = datetime(2026, 11, 1, 12, tzinfo=UTC)
LANDED = VISIT + timedelta(hours=3)
NOW = VISIT + timedelta(hours=4)
PUSH = "https://push.example/"
WRITTEN = s.Written(state="{}", format=1, rules_digest="d", decisions=1, game_time=1000, ended_at=None, build="b",
                    release=1, camp_level=0)


class Recorder:
    def __init__(self) -> None:
        self.sent: list[tuple[str, Mapping[str, str]]] = []

    def send(self, endpoint: str, p256dh: str, auth: str, payload: Mapping[str, str]) -> Delivery:
        self.sent.append((endpoint, payload))
        return Delivery("ok")


@pytest.fixture
def engine(pg_url: str) -> Iterator[Engine]:
    database = open_database(pg_url)
    yield database.engine
    database.close()


def add(engine: Engine, story: bool = True, hours: tuple[int, int] = (0, 0), with_save: bool = True) -> int:
    """An account with a device inside `hours` (equal: any), visited at VISIT, and a save; the device's id."""
    with engine.begin() as conn:
        account = a.create_account(conn, VISIT)
        if with_save:
            s.insert_save(conn, account, VISIT, WRITTEN)
        return store.insert_device(conn, VISIT, store.NewDevice(
            account, PUSH + "one", "p", "a", 24 if not story else None, "UTC", hours[0], hours[1], story=story))


def go(engine: Engine, sender: Recorder, now: datetime, landed: datetime | None = LANDED) -> StoryCounts:
    return run_story(engine, sender, lambda: now, lambda save, account: landed)


def visit(engine: Engine, device: int, at: datetime) -> None:
    with engine.begin() as conn:
        conn.exec_driver_sql("UPDATE reminder_devices SET visited_at = %s WHERE id = %s", (at, device))


def test_the_first_moment_while_away_sends_one_notice_that_names_nothing(engine: Engine):
    add(engine)
    sender = Recorder()
    assert go(engine, sender, NOW) == StoryCounts(devices=1, sent=1)
    [(endpoint, payload)] = sender.sent
    assert endpoint == PUSH + "one" and payload["title"] == "Ostmere" and payload["url"] == "/"
    assert payload["body"] in lines("story_lines.json")


def test_a_second_moment_in_the_same_absence_sends_nothing(engine: Engine):
    add(engine)
    sender = Recorder()
    go(engine, sender, NOW)
    later = NOW + timedelta(hours=5)
    assert go(engine, sender, later, landed=later - timedelta(minutes=1)) == StoryCounts(devices=1, sent_before=1)
    assert go(engine, sender, later + timedelta(minutes=1)) == StoryCounts(devices=1, sent_before=1)
    assert len(sender.sent) == 1


def test_a_return_re_arms_it_for_the_next_absence(engine: Engine):
    device = add(engine)
    sender = Recorder()
    go(engine, sender, NOW)
    back = NOW + timedelta(hours=1)
    visit(engine, device, back)
    assert go(engine, sender, back + timedelta(hours=2), landed=back - timedelta(minutes=30)) == StoryCounts(devices=1)
    again = back + timedelta(hours=3)
    assert go(engine, sender, again, landed=back + timedelta(hours=1)) == StoryCounts(devices=1, sent=1)
    assert len(sender.sent) == 2


def test_it_is_off_by_default_and_a_device_without_it_gets_nothing(engine: Engine):
    add(engine, story=False)
    sender = Recorder()
    assert go(engine, sender, NOW) == StoryCounts()
    assert sender.sent == []


def test_a_moment_the_player_was_present_for_sends_nothing(engine: Engine):
    add(engine)
    sender = Recorder()
    assert go(engine, sender, NOW, landed=VISIT - timedelta(minutes=1)) == StoryCounts(devices=1)
    assert go(engine, sender, NOW, landed=None) == StoryCounts(devices=1)
    assert sender.sent == []


def test_outside_the_notification_times_it_waits_unclaimed_and_logs_a_skip(engine: Engine,
                                                                          capsys: pytest.CaptureFixture[str]):
    logs.setup()
    add(engine, hours=(22, 23))   # NOW is 16:00 UTC
    sender = Recorder()
    assert go(engine, sender, NOW) == StoryCounts(devices=1, outside_hours=1)
    assert sender.sent == []
    assert go(engine, sender, VISIT + timedelta(hours=10, minutes=30)) == StoryCounts(devices=1, sent=1)
    out = capsys.readouterr().out
    assert "event=story.skip" in out and "why=outside_hours" in out and "event=story.sent" in out


def test_the_notice_is_the_same_line_however_often_it_is_asked(engine: Engine):
    add(engine)
    sender = Recorder()
    go(engine, sender, NOW)
    first = sender.sent[0][1]["body"]
    from ashfall_app.reminders.words import story_payload
    assert story_payload(1, VISIT)["body"] == story_payload(1, VISIT)["body"] and first in lines("story_lines.json")


def test_an_account_with_no_save_is_skipped(engine: Engine):
    add(engine, with_save=False)
    sender = Recorder()
    assert go(engine, sender, NOW) == StoryCounts(devices=1)
