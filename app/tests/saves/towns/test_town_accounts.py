"""A town goes where its account goes: into a join, and never out with the unused accounts once it has been played."""
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Connection, select

from ashfall_app.accounts.join import join
from ashfall_app.accounts.sessions import issue
from ashfall_app.db import accounts, towns
from ashfall_app.db.engine import open_database
from ashfall_app.db.tables import towns as table

NOW = datetime(2026, 10, 1, 12, tzinfo=UTC)
WORDS = b"w" * 32


@pytest.fixture
def conn(pg_url: str) -> Iterator[Connection]:
    database = open_database(pg_url)
    with database.engine.begin() as c:
        yield c
    database.close()


def account(conn: Connection, actions: int | None) -> int:
    made = accounts.create_account(conn, NOW)
    if actions is not None:
        assert towns.begin(conn, made, towns.Written("{}", actions, 0), NOW)
    return made


def owners(conn: Connection) -> list[int]:
    return [int(i) for i in conn.execute(select(table.c.account_id).order_by(table.c.account_id)).scalars()]


def joined(conn: Connection, here: int, there: int, merge: bool = True) -> str:
    accounts.set_words(conn, there, WORDS, NOW)
    return join(conn, issue(conn, here, NOW, None), "words", WORDS, NOW, merge, 10, None).kind


def test_an_account_whose_town_was_played_isnt_unused(conn: Connection):
    played, untouched = account(conn, 1), account(conn, 0)
    assert accounts.delete_empty_accounts(conn, NOW + timedelta(days=1), 10) == 1
    assert owners(conn) == [played] and accounts.account(conn, untouched) is None


def test_a_join_asks_first_and_then_takes_the_town_along(conn: Connection):
    here, there = account(conn, 1), account(conn, None)
    assert joined(conn, here, there, merge=False) == "confirm"
    assert owners(conn) == [here]
    assert joined(conn, here, there) == "joined"
    assert owners(conn) == [there]


def test_two_towns_are_never_made_one(conn: Connection):
    here, there = account(conn, 1), account(conn, 1)
    assert joined(conn, here, there) == "full"
    assert owners(conn) == [here, there]


def test_a_joined_towns_journal_goes_with_it(conn: Connection):
    here, there = account(conn, 1), account(conn, None)
    assert towns.land(conn, here, 0, towns.Written("{}", 1, 0), NOW, lines=[(1, "x")]).stored
    assert joined(conn, here, there) == "joined"
    assert towns.said_on(conn, there, 1) == ["x"]
