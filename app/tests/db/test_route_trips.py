"""Round trips of each route a returning player's page calls, pinned. From the second site each trip is ~11 ms
(docs/decisions/saves.md), so a route's trips are its latency; a BEGIN and a COMMIT are trips as much as a statement. The
pool's read-only check is one more on a connection that wasn't asked within PROVED_S (db/writable.py), which none here
is. Counted where psycopg sends, through the real app: each command (BEGIN, COMMIT) and each statement, not the one-off
prepare a repeated statement earns."""
from collections.abc import Callable, Generator
from typing import Any

import pytest
from psycopg import Connection
from psycopg import _cursor_base as cursors
from sqlalchemy import text

from tests.db.test_one_checkout import engine_of
from tests.game_client import GameClient
from tests.saves.towns.conftest import NO, SHOWN, Town

SENDS = (
    (Connection, "_exec_command"),
    (cursors.BaseCursor, "_execute_send"),
    (cursors.BaseCursor, "_send_query_prepared"),
)

HELD = {
    "begin, signed in": 12,
    "me": 2,
    "view": 2,
    "open": 5,
    "advance": 5,
    "forecast": 2,
    "decide": 6,
    "games": 2,
    "devices": 2,
    "advance, renewing the session": 9,
    "begin, no account": 22,
    "keep a return": 5,
}
"""Each route's trips, held as the structural gates' ledgers are (docs/engineering.md, "Structural gates"): a route over
its count fails, and one under it fails until the count is lowered. Never raised."""

TOWN_HELD = {
    "open": 2,
    "act": 2,
    "act, with lines for the record": 2,
    "look": 2,
}
"""The new game's three routes that write, held the same way."""


@pytest.fixture
def trips(monkeypatch: pytest.MonkeyPatch) -> Generator[list[int]]:
    """One entry per round trip psycopg makes on any connection, appended as it is sent."""
    seen: list[int] = []

    def counted(original: Callable[..., Any]) -> Callable[..., Any]:
        def send(*args: Any, **kwargs: Any) -> Any:
            seen.append(1)
            return original(*args, **kwargs)
        return send

    for owner, name in SENDS:
        monkeypatch.setattr(owner, name, counted(getattr(owner, name)))
    yield seen


def test_a_transaction_outside_a_request_is_counted(game: GameClient, trips: list[int]):
    """The control: BEGIN, the statement and COMMIT are three trips."""
    engine = engine_of(game)
    before = len(trips)
    with engine.begin() as conn:
        conn.execute(text("SELECT 1"))
    assert len(trips) - before == 3


def test_each_route_takes_its_round_trips(game: GameClient, trips: list[int]):
    client = game.client

    def taken(call: Callable[[], Any]) -> int:
        before = len(trips)
        r = call()
        assert r.status_code < 500, r.text
        return len(trips) - before

    first = game.begin()
    save = first["save"]["save_id"]
    after = first["step"]["decisions"]
    counts = {
        "begin, signed in": taken(lambda: client.post("/api/saves")),
        "me": taken(lambda: client.get("/api/me")),
        "view": taken(lambda: client.get(f"/api/saves/{save}/view")),
        "open": taken(lambda: client.post(f"/api/saves/{save}/open")),
        "advance": taken(lambda: game.advance(save)),
        "forecast": taken(lambda: client.post(f"/api/saves/{save}/forecast")),
        "decide": taken(lambda: game.decide(save, {"kind": "tap_card", "card": "stand_up"}, after)),
        "games": taken(lambda: client.get("/api/saves")),
        "devices": taken(lambda: client.get("/api/me/devices")),
        "keep a return": taken(lambda: client.put(f"/api/saves/{save}/presentation",
                                                  json={"visits": [{"left": 0, "back": 86400}]})),
    }
    game.clock.tick(days=2)
    counts["advance, renewing the session"] = taken(lambda: game.advance(save))
    counts["begin, no account"] = taken(lambda: game.stranger().post("/api/saves"))
    as_held(counts, HELD)


def as_held(counts: dict[str, int], held: dict[str, int]) -> None:
    over = {k: (n, held[k]) for k, n in counts.items() if n > held[k]}
    under = {k: (n, held[k]) for k, n in counts.items() if n < held[k]}
    assert not over, f"(trips, held): a route takes more round trips than it did; cut them, never raise HELD: {over}"
    assert not under, f"(trips, held): a route takes fewer round trips; lower HELD to match: {under}"
    assert counts.keys() == held.keys()


def test_the_new_games_routes_take_their_round_trips(game: GameClient, trips: list[int]):
    town = Town(game)
    town.begin()
    town.open()
    game.clock.tick(60)
    look = {"card_ids": ["chore"], "question_ids": ["ask"], "page_ids": [], "note_ids": [], "other_ids": []}

    def taken(call: Callable[[], Any]) -> int:
        rev, before = town.row()[0], len(trips)
        call()
        found = len(trips) - before
        assert town.row()[0] > rev, "it stored nothing"
        return found

    as_held({
        "open": taken(town.open),
        "act, with lines for the record": taken(lambda: town.act(SHOWN, 0)),
        "act": taken(lambda: town.act(NO, 1)),
        "look": taken(lambda: town.post("/look", look)),
    }, TOWN_HELD)
