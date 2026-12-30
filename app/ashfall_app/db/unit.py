"""One pool checkout per request (docs/decisions.md, "A database failover is replayed once, or answered 503"). The
route class opens a unit around each request (api/route.py); every `begin` or `read` inside it runs on the unit's
connection, taken from the pool at the first and held to the end. Outside a unit (startup, tools, tests) each is a
plain `engine.begin()`, its own checkout and transaction.

A `begin` block commits when it ends and rolls back when it raises, as `engine.begin()` does, so every write commits
where it did with a transaction of its own: a replay's test of whether a write reached COMMIT (failover.py) reads the
same. A `read` block runs only plain reads (no lock, no write), and in a unit runs them in autocommit, outside any
transaction: a BEGIN and a COMMIT are a round trip each, and under READ COMMITTED a transaction gives plain reads
nothing, since each statement takes its own snapshot. A `single` block is one statement that writes, in autocommit
too: the statement is its own transaction, committed in the trip that sends it, and failover.py counts it as such.
`release` gives the connection back before a long computation that should hold none. Blocks do not nest."""
from collections.abc import Generator
from contextlib import AbstractContextManager, contextmanager, suppress
from contextvars import ContextVar
from dataclasses import dataclass

import psycopg
from sqlalchemy import Connection, Engine


@dataclass
class _Unit:
    conn: Connection | None = None


_current: ContextVar[_Unit | None] = ContextVar("ashfall_unit", default=None)


@contextmanager
def scope() -> Generator[None]:
    """A unit for the request running in this context; its connection goes back to the pool when it ends."""
    found = _Unit()
    token = _current.set(found)
    try:
        yield
    finally:
        _current.reset(token)
        _close(found)


def begin(engine: Engine) -> AbstractContextManager[Connection]:
    """A connection in a transaction that commits when the block ends: the unit's, or `engine.begin()` outside one."""
    found = _current.get()
    return engine.begin() if found is None else _joined(found, engine)


def read(engine: Engine) -> AbstractContextManager[Connection]:
    """`begin` for a block of plain reads: in a unit, its connection in autocommit, sending no BEGIN or COMMIT."""
    found = _current.get()
    return engine.begin() if found is None else _untransacted(found, engine)


def single(engine: Engine) -> AbstractContextManager[Connection]:
    """`begin` for a block of one statement: in a unit, the statement commits by itself, whether or not the block then raises."""
    return read(engine)


def settle() -> None:
    """Commits a transaction the unit still holds open; does nothing outside a unit or with none open."""
    found = _current.get()
    if found is not None and found.conn is not None and found.conn.in_transaction():
        found.conn.commit()


def release() -> None:
    """`settle`, then gives the unit's connection back to the pool, for a request about to compute for long holding
    none; its next block takes another."""
    settle()
    discard()


def discard() -> None:
    """Gives the unit's connection back after a failover, so the request's replay takes a new one from the pool."""
    found = _current.get()
    if found is not None:
        _close(found)


@contextmanager
def _joined(found: _Unit, engine: Engine) -> Generator[Connection]:
    if found.conn is None:
        found.conn = engine.connect()
    conn = found.conn
    try:
        yield conn
    except BaseException:
        if conn.in_transaction():
            conn.rollback()
        raise
    conn.commit()


@contextmanager
def _untransacted(found: _Unit, engine: Engine) -> Generator[Connection]:
    """The unit's connection with psycopg in autocommit for the block. SQLAlchemy still opens and ends its own
    transaction around it, its events firing as for any block, but psycopg, idle on the server, sends nothing for
    either. Autocommit is set back before the block ends: the pool lends a connection as it was given back."""
    with _joined(found, engine) as conn:
        driver = conn.connection.driver_connection
        assert isinstance(driver, psycopg.Connection)
        driver.autocommit = True
        try:
            yield conn
        finally:
            with suppress(psycopg.Error):   # a broken connection refuses the change, and the pool discards it
                driver.autocommit = False


def _close(found: _Unit) -> None:
    conn, found.conn = found.conn, None
    if conn is not None:
        conn.close()
