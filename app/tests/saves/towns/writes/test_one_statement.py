"""A request's write is one statement that commits itself (db/towns.py `land`), on a connection that isn't asked first whether it takes
writes (db/writable.py `Check`): it lands whole, once or not at all, whatever becomes of the connection."""
from collections.abc import Callable
from typing import Any

import psycopg
import pytest
from sqlalchemy import event, func, insert, select

from ashfall_app.accounts import limits
from ashfall_app.db.engine import Database
from ashfall_app.db.tables import town_said, towns, tries
from ashfall_app.game import api
from tests.db.test_failover import terminate
from tests.saves.towns.conftest import NO, SHOWN, Town


def ready(town: Town) -> None:
    town.begin()
    town.open()
    town.act(SHOWN, 0)


def stored(town: Town) -> tuple[Any, ...]:
    with town.engine.connect() as conn:
        lines, counted = (conn.execute(select(func.count()).select_from(t)).scalar_one() for t in (town_said, tries))
    return (*town.row(), lines, counted)


def test_an_action_over_the_limit_stores_nothing(town: Town):
    ready(town)
    with town.engine.begin() as conn:
        who = f"town:{conn.execute(select(towns.c.account_id)).scalar_one()}".encode()
        conn.execute(insert(tries), [{"kind": limits.DECISION, "who": who, "at": town.game.clock()}] * (limits.DECISIONS_PER_MINUTE - 1))
    before = stored(town)
    r = town.post("/act", {"after": 1, "action": NO})
    assert (r.status_code, r.json()["code"], r.headers["Retry-After"]) == (429, "rate_limited", "60")
    assert stored(town) == before
    town.game.clock.tick(61)
    assert town.act(NO, 1)["view"]["actions"] == 2


def read_only(town: Town, pg_url: str) -> None:
    """Every pooled connection is to a member that takes no more writes and has dropped nobody."""
    pool = _pool(town)
    held = [pool.getconn() for _ in range(pool.get_stats()["pool_size"])]
    for conn in held:
        conn.autocommit = True
        conn.execute("SET default_transaction_read_only = on")
        conn.autocommit = False
        pool.putconn(conn)


def dropped(town: Town, pg_url: str) -> None:
    pool = _pool(town)
    conn = pool.getconn()
    terminate(pg_url)(conn)
    pool.putconn(conn)


def _pool(town: Town) -> Any:
    database: Database = town.game.app.state.db
    return database.pool


@pytest.mark.parametrize(("demoted", "replayed"), [(read_only, 1), (dropped, 0)])
def test_a_primary_demoted_while_the_game_works_costs_no_action(town: Town, pg_url: str, monkeypatch: pytest.MonkeyPatch,
                                                                capsys: pytest.CaptureFixture[str], demoted: Callable[[Town, str], None], replayed: int):
    """Between the request's read and its write, on connections that were asked a moment ago."""
    ready(town)
    before, real, works = stored(town), api.act, list[int]()

    def act(*a: Any) -> Any:
        works.append(1)
        if len(works) == 1:
            demoted(town, pg_url)
        return real(*a)

    monkeypatch.setattr(api, "act", act)
    capsys.readouterr()
    assert town.act(NO, 1)["view"]["actions"] == 2
    assert capsys.readouterr().out.count("kind=readonly sqlstate=25006 replayed=true") == replayed == len(works) - 1
    after = stored(town)
    assert (after[0], after[3]) == (before[0] + 1, before[3] + 1)


@pytest.mark.parametrize("landed", [False, True])
def test_a_connection_lost_under_the_write_is_not_replayed_and_the_action_sent_again_is_done_once(town: Town, pg_url: str, landed: bool):
    """`landed`: the server had committed it, and only its answer was lost. The two look the same from here."""
    ready(town)
    before, sent = stored(town), list[str]()

    @event.listens_for(town.engine, "before_cursor_execute")
    def lost(conn: Any, cursor: Any, statement: str, parameters: Any, *rest: Any) -> None:
        if "UPDATE towns" in statement:
            sent.append(statement)
            if len(sent) == 1:
                if landed:
                    with psycopg.connect(pg_url, autocommit=True) as other:
                        other.execute(statement.encode(), parameters)
                terminate(pg_url)(cursor.connection)

    r = town.post("/act", {"after": 1, "action": NO})
    assert (r.status_code, r.json()["code"], len(sent)) == (503, "save_unavailable", 1)
    assert stored(town)[0] == before[0] + landed
    assert town.act(NO, 1)["view"]["actions"] == 2
    after = stored(town)
    assert (after[0], after[3]) == (before[0] + 1, before[3] + 1)
