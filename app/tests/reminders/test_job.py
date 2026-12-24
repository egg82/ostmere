"""`python -m ashfall_app.jobs reminders`: the entry point."""
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import update

from ashfall_app import engine as e
from ashfall_app import logs
from ashfall_app.db import accounts
from ashfall_app.db.stored import ahead as kept_rows
from ashfall_app.db import saves as rows
from ashfall_app.db.engine import open_database
from ashfall_app.db.tables import saves
from ashfall_app.jobs import __main__ as jobs
from ashfall_app.jobs import reminders as job

from ashfall_app.saves.write import written
from tests.reminders.fakepush import vapid_config
from tests.shipped_ruleset import ShippedRuleset


@pytest.fixture(autouse=True)
def unreleased(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(job, "RELEASED", False)


@pytest.mark.parametrize("released", [False, True])
def test_once_the_new_game_is_released_a_run_does_nothing_but_say_so(
        released: bool, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    """Keys and no database is a usage error while the old game is played: after the release nothing is even looked for."""
    monkeypatch.setattr(job, "RELEASED", released)
    cfg = vapid_config()
    env = {"VAPID_PUBLIC_KEY": cfg.public_key, "VAPID_PRIVATE_KEY": cfg.private_key, "VAPID_SUBJECT": cfg.subject}
    logs.setup()
    assert job.main(env) == (0 if released else 2)
    out = capsys.readouterr().out
    assert ("event=reminders.skip why=new_game_released" in out) is released


def test_with_no_vapid_config_the_job_logs_a_skip_and_exits_zero(capsys: pytest.CaptureFixture[str]):
    logs.setup()
    assert job.main({}) == 0
    out = capsys.readouterr().out
    assert "event=reminders.skip" in out and "why=no_vapid_config" in out and "reminders.run" not in out


def test_half_a_config_is_no_config(capsys: pytest.CaptureFixture[str]):
    logs.setup()
    assert job.main({"VAPID_PUBLIC_KEY": vapid_config().public_key}) == 0
    assert "event=reminders.skip" in capsys.readouterr().out


def test_keys_without_a_subject_are_no_config(capsys: pytest.CaptureFixture[str]):
    logs.setup()
    cfg = vapid_config()
    assert job.main({"VAPID_PUBLIC_KEY": cfg.public_key, "VAPID_PRIVATE_KEY": cfg.private_key}) == 0
    assert "event=reminders.skip" in capsys.readouterr().out


def test_keys_but_no_database_is_a_usage_error():
    cfg = vapid_config()
    env = {"VAPID_PUBLIC_KEY": cfg.public_key, "VAPID_PRIVATE_KEY": cfg.private_key, "VAPID_SUBJECT": cfg.subject}
    assert job.main(env) == 2


def test_an_unknown_job_name_is_a_usage_error():
    assert jobs.main(["nope"]) == 2
    assert jobs.main([]) == 2


def test_a_job_that_raises_is_logged_with_its_type_and_fails(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    def boom() -> int:
        raise RuntimeError("secret-endpoint-in-a-message")
    monkeypatch.setitem(jobs.JOBS, "reminders", boom)
    assert jobs.main(["reminders"]) == 1
    out = capsys.readouterr().out
    assert "event=job.failed" in out and "exc=RuntimeError" in out and "secret-endpoint" not in out


@pytest.mark.parametrize("released", [False, True])
def test_with_a_database_and_no_vapid_config_the_job_keeps_saves_ahead_until_the_release(
        released: bool, monkeypatch: pytest.MonkeyPatch, pg_url: str, shipped_ruleset: ShippedRuleset,
        capsys: pytest.CaptureFixture[str]):
    monkeypatch.setattr(job, "RELEASED", released)
    rs, now = shipped_ruleset.rs, datetime.now(UTC)
    database = open_database(pg_url)
    try:
        with database.engine.begin() as conn:
            account = accounts.create_account(conn, now)
            save_id = rows.insert_save(conn, account, now, written(e.new_save(rs.rules), 0, rs))
            conn.execute(update(saves).where(saves.c.id == save_id).values(started_at=now - timedelta(hours=2)))
        logs.setup()
        assert job.main({"DATABASE_URL": pg_url}) == 0
        with database.engine.connect() as conn:
            kept = kept_rows.kept(conn, save_id)
    finally:
        database.close()
    out = capsys.readouterr().out
    assert "event=reminders.skip" in out
    if released:
        assert kept is None and "event=ahead.run" not in out
    else:
        assert "event=ahead.run saves=1" in out
        assert kept is not None and kept.game_time >= 2 * 3600
