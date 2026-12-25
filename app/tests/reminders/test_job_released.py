"""The reminders job on both sides of the release (ashfall_app.RELEASED): the absence reminder goes on, and all that is the old
game's stops, unloaded."""
import re
import subprocess
import sys
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import Engine

from ashfall_app.db import accounts
from ashfall_app.db import reminders as store
from ashfall_app.db.engine import open_database
from ashfall_app.jobs import __main__ as jobs
from ashfall_app.jobs import reminders as job
from ashfall_app.reminders.config import Config
from ashfall_app.reminders.sender import WebPushSender
from tests.reminders.fakepush import push_service, subscription_keys, vapid_config

APP = Path(__file__).resolve().parents[2]
SECRET = "token-that-must-not-be-logged"
OLD_RUNS = {"hands_free.run", "ahead.run", "story.run"}
"""Each says so on every run. The writer's queue has a line only when it held something."""


@pytest.fixture
def engine(pg_url: str) -> Iterator[Engine]:
    database = open_database(pg_url)
    yield database.engine
    database.close()


def add(engine: Engine, endpoint: str, after_hours: int | None = 24, hands_free: bool = False, story: bool = False) -> int:
    """A browser of an account of its own, last visited two days ago, with any hour good."""
    p256dh, auth = subscription_keys()
    visited = datetime.now(UTC) - timedelta(days=2)
    with engine.begin() as conn:
        account = accounts.create_account(conn, visited)
        return store.insert_device(conn, visited, store.NewDevice(
            account, endpoint, p256dh, auth, after_hours, "UTC", 0, 0, hands_free, story))


def stored(engine: Engine) -> dict[int, dict[str, Any]]:
    with engine.connect() as conn:
        return {r["id"]: dict(r) for r in conn.exec_driver_sql("SELECT * FROM reminder_devices").mappings()}


def ran(released: bool, pg_url: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> list[str]:
    """The log lines of a run by its entry point, its pushes let through to localhost."""
    def sender(cfg: Config) -> WebPushSender:
        return WebPushSender(cfg, allowed=lambda e: True)

    cfg = vapid_config()
    monkeypatch.setattr(job, "RELEASED", released)
    monkeypatch.setattr(job, "WebPushSender", sender)
    for name, value in {"VAPID_PUBLIC_KEY": cfg.public_key, "VAPID_PRIVATE_KEY": cfg.private_key, "VAPID_SUBJECT": cfg.subject,
                        "DATABASE_URL": pg_url}.items():
        monkeypatch.setenv(name, value)
    capsys.readouterr()
    assert jobs.main(["reminders"]) == 0
    return capsys.readouterr().out.splitlines()


def events(lines: list[str]) -> set[str]:
    return {m[1] for ln in lines if (m := re.search(r" event=(\S+)", ln))}


@pytest.mark.parametrize("released", [False, True])
def test_the_absence_reminder_is_sent_once_on_both_sides_of_the_release(
        released: bool, engine: Engine, pg_url: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    with push_service() as (base, seen):
        add(engine, f"{base}/201/{SECRET}")
        add(engine, f"{base}/410/{SECRET}")
        add(engine, f"{base}/500/{SECRET}")
        lines = ran(released, pg_url, monkeypatch, capsys)
        assert sorted(p[1:4] for p in seen.paths) == ["201", "410", "500"]
        ran(released, pg_url, monkeypatch, capsys)
        assert len(seen.paths) == 3
    [said] = [ln for ln in lines if " event=reminders.run " in ln]
    assert " due=3 sent=1 gone=1 failed=1 pruned=0" in said
    assert (" off=hands_free,story" in said) is released
    assert SECRET not in "".join(lines) and "127.0.0.1" not in "".join(lines) and "account=" not in said


def test_released_a_device_with_only_the_later_kinds_on_is_sent_nothing_and_is_unchanged(
        engine: Engine, pg_url: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    with push_service() as (base, seen):
        ids = [add(engine, f"{base}/201/a", None, hands_free=True), add(engine, f"{base}/201/b", None, story=True),
               add(engine, f"{base}/201/c", None, hands_free=True, story=True)]
        before = stored(engine)
        ran(True, pg_url, monkeypatch, capsys)
        assert seen.paths == []
    assert sorted(before) == sorted(ids) and stored(engine) == before


@pytest.mark.parametrize("released", [False, True])
def test_the_old_games_parts_run_until_the_release(
        released: bool, pg_url: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    found = events(ran(released, pg_url, monkeypatch, capsys))
    assert "reminders.run" in found
    assert found & OLD_RUNS == (set() if released else OLD_RUNS)


RUN = """
import sys, ashfall_app
ashfall_app.RELEASED = True
from ashfall_app.jobs.__main__ import main
def loaded():
    print("LOADED", *sorted({".".join(m.split(".")[:2]) for m in sys.modules if m.startswith("ashfall_app.")}))
assert main(["reminders"]) == 0
loaded()
import ashfall_app.jobs.old_game
loaded()
"""


def test_released_no_old_rules_are_loaded(pg_url: str):
    """In a process of its own, as the CronJob runs it: this one has the whole app loaded."""
    cfg = vapid_config()
    env = {"VAPID_PUBLIC_KEY": cfg.public_key, "VAPID_PRIVATE_KEY": cfg.private_key, "VAPID_SUBJECT": cfg.subject, "DATABASE_URL": pg_url}
    out = subprocess.run([sys.executable, "-c", RUN], cwd=APP, env=env, capture_output=True, text=True, check=True).stdout
    assert " event=reminders.run " in out
    released, control = [set(ln.split()[1:]) for ln in out.splitlines() if ln.startswith("LOADED")]
    old = {f"ashfall_app.{m}" for m in ("rules", "engine", "saves", "writer")}
    assert not released & old, "a released run"
    assert old <= control, "the control: with the old game's part they are seen"
