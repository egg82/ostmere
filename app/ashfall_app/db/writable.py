"""The pool's `check` for a database with one writable member among several."""
import select
import time
from collections.abc import Callable
from contextlib import suppress
from typing import Any
from weakref import WeakKeyDictionary

import psycopg
from psycopg_pool import ConnectionPool


PROVED_S = 30.0
"""How long a connection that passed the check is lent without asking the server again: asking is a round trip, on every checkout."""


class ReadOnlyConnection(psycopg.OperationalError):
    """The connection is to a member that no longer takes writes."""


def refuse_read_only(conn: psycopg.Connection[Any]) -> None:
    """A pool `check` (psycopg_pool.ConnectionPool(check=...)): returns quietly when the
    connection answers and its next transaction would be read-write, and raises when it is not usable:
    ReadOnlyConnection when the server reports `transaction_read_only` on (a primary demoted by a failover, or a
    standby promoted past), psycopg's own error when the connection is closed or broken. A read-only connection is
    shut before the raise: the pool puts back a failed connection that is still open, so only a shut one is discarded.
    The pool then lends another, so a request never starts on a member that cannot take its writes. Leaves a usable
    connection idle, its autocommit as found."""
    restore = not conn.autocommit
    conn.autocommit = True
    try:
        row = conn.execute("SHOW transaction_read_only").fetchone()
    finally:
        if restore:
            with suppress(Exception):   # a closed connection: the execute above already raised
                conn.autocommit = False
    if row is None or row[0] != "off":
        conn.pgconn.finish()   # not close(): with close_returns a pooled connection's close() gives it back to the pool
        raise ReadOnlyConnection("the connection is read-only")


def refuse_read_only_and_drain(conn: psycopg.Connection[Any], pool: ConnectionPool[Any]) -> None:
    """`refuse_read_only` for a pool's `check`, which on a refusal also drains `pool`: the other idle connections went to
    the same demoted member, and left to be refused one by one the pool's backoff between failed checkouts spends the
    checkout budget. The drained connections are replaced by new ones, which reach the writable member."""
    try:
        refuse_read_only(conn)
    except ReadOnlyConnection:
        pool.drain()
        raise


class Check:
    """A pool's `check` that asks the server (`refuse_read_only_and_drain`) only when it has reason to. A connection that passed within
    PROVED_S is lent again at once, unless its socket has something to read, which on an idle connection is the server ending it, or a
    request has met a failover since (`doubt`).

    So a member that stopped taking writes in that time can still be lent once. One that dropped its connections shows on the socket, as
    soon as word of it has come. One that kept them refuses the write, which stored nothing: the request is replayed (api/replay.py),
    and the refusal was the doubt that has every connection asked again."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock, self._doubts = clock, 0
        self._passed = WeakKeyDictionary[psycopg.Connection[Any], tuple[int, float]]()
        """For each connection, the doubts there had been and the time when it was last asked."""

    def __call__(self, conn: psycopg.Connection[Any], pool: ConnectionPool[Any]) -> None:
        asking = (self._doubts, self._clock())
        doubts, at = self._passed.get(conn, (-1, 0.0))
        if doubts == asking[0] and asking[1] - at < PROVED_S and not _spoken_to(conn):
            return
        refuse_read_only_and_drain(conn, pool)
        self._passed[conn] = asking

    def doubt(self) -> None:
        """A failover was met: no connection is lent again before the server has answered for it."""
        self._doubts += 1


def _spoken_to(conn: psycopg.Connection[Any]) -> bool:
    waiting = select.poll()
    waiting.register(conn.fileno(), select.POLLIN)
    return bool(waiting.poll(0))
