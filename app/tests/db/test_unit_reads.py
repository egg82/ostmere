"""A unit's read blocks run in autocommit (db/unit.py), and only they: the block after one is a transaction again, and
the connection goes back to the pool as it came."""
from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select

from ashfall_app.db import accounts as a
from ashfall_app.db import unit
from ashfall_app.db.engine import Database, open_database
from ashfall_app.db.tables import accounts

T0 = datetime(2026, 1, 1, tzinfo=UTC)


@pytest.fixture
def db(pg_url: str) -> Iterator[Database]:
    found = open_database(pg_url, max_size=1)   # one connection, so the pool lends the unit's back
    yield found
    found.close()


def count(db: Database) -> int:
    with db.engine.connect() as conn:
        return int(conn.execute(select(func.count()).select_from(accounts)).scalar_one())


def test_a_write_after_a_read_still_rolls_back_whole(db: Database):
    with unit.scope():
        with unit.read(db.engine) as conn:
            driver = conn.connection.driver_connection
            assert driver is not None and driver.autocommit   # the control: the read itself is in autocommit
        with pytest.raises(RuntimeError), unit.begin(db.engine) as conn:
            a.create_account(conn, T0)
            raise RuntimeError("after the write")
    assert count(db) == 0


def test_the_pool_lends_the_connection_out_of_autocommit(db: Database):
    with unit.scope():
        with unit.read(db.engine) as conn:
            conn.execute(select(1))
    with db.pool.connection() as lent:
        assert lent.autocommit is False


def test_a_read_that_raises_gives_the_connection_back_out_of_autocommit(db: Database):
    with unit.scope():
        with pytest.raises(RuntimeError), unit.read(db.engine):
            raise RuntimeError("inside the read")
    with db.pool.connection() as lent:
        assert lent.autocommit is False
