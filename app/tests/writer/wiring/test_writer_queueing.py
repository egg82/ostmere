"""A return queues the writer's arrival jobs (db/writer_jobs.py `queued`, run by the save presentation write): one per
game day after the return's `left` and up to its `back` on which people joined, none for a day a write already queued,
none for a return the save already kept; each job carries the returns the save had before it."""
from collections.abc import Sequence
from typing import Any

from sqlalchemy import select

from ashfall_app.db.saves import append_lines
from ashfall_app.db.stored.writer_tables import writer_jobs
from ashfall_app.db.writer_jobs import DAY_S
from tests.db.test_one_checkout import engine_of
from tests.game_client import GameClient
from tests.shipped_ruleset import ShippedRuleset


def with_arrivals(game: GameClient, rs: ShippedRuleset, lines: Sequence[tuple[int, int]]) -> int:
    """A new save whose log holds, for each (game second, i), the i-th arrival key at that second."""
    save: int = game.begin()["save"]["save_id"]
    keys = sorted(rs.rs.arrivals)
    with engine_of(game).begin() as conn:
        append_lines(conn, save, [(at, keys[i]) for at, i in lines])
    return save


def keep_returns(game: GameClient, save: int, *visits: tuple[int, int]) -> None:
    r = game.client.put(f"/api/saves/{save}/presentation",
                        json={"visits": [{"left": left, "back": back} for left, back in visits]})
    assert r.status_code == 200, r.text


def queued(game: GameClient, save: int) -> list[tuple[Any, ...]]:
    j = writer_jobs.c
    with engine_of(game).connect() as conn:
        rows = conn.execute(select(j.kind, j.day, j.returning).where(j.save_id == save).order_by(j.day)).all()
    return [tuple(r) for r in rows]


def test_a_return_queues_one_arrival_job_per_day_people_came(game: GameClient, shipped_ruleset: ShippedRuleset):
    left = DAY_S // 2
    save = with_arrivals(game, shipped_ruleset, [(left, 2), (DAY_S + 10, 0), (2 * DAY_S - 1, 1), (3 * DAY_S + 5, 2),
                                                 (4 * DAY_S + 1, 0)])
    keep_returns(game, save, (left, 4 * DAY_S))
    assert queued(game, save) == [("arrival", 1, 0), ("arrival", 3, 0)], \
        "days 1 and 3, once each (day 1's last second is day 1); day 0's line at `left` was seen before leaving and " \
        "day 4's is past `back`"


def test_a_return_kept_again_queues_nothing_more_and_a_later_one_counts_the_first(
        game: GameClient, shipped_ruleset: ShippedRuleset):
    save = with_arrivals(game, shipped_ruleset, [(DAY_S + 10, 0), (5 * DAY_S + 1, 1)])
    keep_returns(game, save, (DAY_S, 2 * DAY_S))
    keep_returns(game, save, (DAY_S, 2 * DAY_S))
    assert queued(game, save) == [("arrival", 1, 0)]
    keep_returns(game, save, (DAY_S, 2 * DAY_S), (4 * DAY_S, 6 * DAY_S))
    assert queued(game, save) == [("arrival", 1, 0), ("arrival", 5, 1)]


def test_a_write_that_brings_no_return_queues_nothing(game: GameClient, shipped_ruleset: ShippedRuleset):
    save = with_arrivals(game, shipped_ruleset, [(DAY_S + 10, 0)])
    r = game.client.put(f"/api/saves/{save}/presentation", json={"rule_seen": True})
    assert r.status_code == 200, r.text
    keep_returns(game, save, (2 * DAY_S, 3 * DAY_S))
    assert queued(game, save) == [], "a return over days no one came on queues no job"
