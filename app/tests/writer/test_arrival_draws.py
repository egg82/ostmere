"""Each save's count of the writer's earlier jobs per kind (writer/counts.py Draws), which the queue passes as Job.draw:
it rises by one per job, per save and kind; a job not queued takes none; in Postgres (db/writer_counts.py PgDraws) a
freshly started queue goes on from the stored count, and the rows go with their save."""
from collections.abc import Iterator
from datetime import date

import pytest
from sqlalchemy import Engine, delete, func, select

from ashfall_app.db import accounts as a
from ashfall_app.db import saves as s
from ashfall_app.db.engine import open_database
from ashfall_app.db.stored.writer_tables import writer_draws
from ashfall_app.db.tables import saves
from ashfall_app.db.writer_counts import PgDraws
from ashfall_app.writer.counts import Draws
from ashfall_app.writer.queue import Queue
from ashfall_app.writer.service import Registry, Writer
from tests.db.test_records import T0, written
from tests.kills import kills
from tests.writer.fixture_kinds import ARRIVAL, QUEST, ask

DAY = date(2026, 11, 16)


def boot(draws: Draws | None = None) -> Queue:
    """A queue as a freshly started process builds it, both saves visited today."""
    q = Queue(Writer(Registry((ARRIVAL, QUEST))), lambda: DAY, draws=draws)
    for save in ("1", "2"):
        q.visit(save, 0)
    return q


def draws(q: Queue, save: str, kind: str, n: int) -> list[int]:
    out: list[int] = []
    for _ in range(n):
        job = ask(q, save, kind=kind)
        assert job is not None
        out.append(job.draw)
    return out


@kills(5, 6)
def test_the_draw_rises_by_one_per_job_of_the_save_and_kind():
    q = boot()
    assert draws(q, "1", ARRIVAL.name, 3) == [0, 1, 2]
    assert draws(q, "1", QUEST.name, 2) == [0, 1], "another kind counts its own"
    assert draws(q, "2", ARRIVAL.name, 1) == [0], "another save counts its own"
    assert draws(q, "1", ARRIVAL.name, 1) == [3]


@kills(7)
def test_a_job_for_a_save_not_played_today_takes_no_draw():
    q = boot()
    assert ask(q, "3") is None
    q.visit("3", 0)
    assert draws(q, "3", ARRIVAL.name, 1) == [0]


def test_the_drawn_job_is_the_one_the_queue_runs():
    q = boot()
    draws(q, "1", ARRIVAL.name, 2)
    assert [job.draw for job, _ in q.drain()] == [0, 1]


@pytest.fixture
def engine(pg_url: str) -> Iterator[Engine]:
    database = open_database(pg_url)
    yield database.engine
    database.close()


def new_saves(engine: Engine) -> list[str]:
    """Two saves rows, by id as the queue's text ids."""
    with engine.begin() as conn:
        account = a.create_account(conn, T0)
        return [str(s.insert_save(conn, account, T0, written())) for _ in range(2)]


@kills(8, 10)
def test_a_restarted_queue_goes_on_from_the_stored_count(engine: Engine):
    one, two = new_saves(engine)
    first = Queue(Writer(Registry((ARRIVAL,))), lambda: DAY, draws=PgDraws(engine))
    first.visit(one, 0)
    first.visit(two, 0)
    assert draws(first, one, ARRIVAL.name, 2) == [0, 1]
    second = Queue(Writer(Registry((ARRIVAL,))), lambda: DAY, draws=PgDraws(engine))
    second.visit(one, 0)
    second.visit(two, 0)
    assert draws(second, one, ARRIVAL.name, 1) == [2]
    assert draws(second, two, ARRIVAL.name, 1) == [0]


@kills(9)
def test_the_counts_go_with_their_save(engine: Engine):
    one, two = new_saves(engine)
    store = PgDraws(engine)
    store.take(one, ARRIVAL.name)
    store.take(two, ARRIVAL.name)
    with engine.begin() as conn:
        conn.execute(delete(saves).where(saves.c.id == int(one)))
        left = conn.execute(select(writer_draws.c.save_id, func.count()).group_by(writer_draws.c.save_id)).all()
    assert [(str(r[0]), r[1]) for r in left] == [(two, 1)]
