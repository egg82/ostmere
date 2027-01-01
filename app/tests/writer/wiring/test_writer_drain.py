"""The jobs worker drains the writer's queued jobs (jobs/writer.py): a written line is stored by save, kind and day with
the count it was written for, and served by the next open, which before the drain served none, so the page shows its
own line; a job answered by its stand-in (the null writer, a failed call) stores nothing; jobs and lines go with their
save. No model is called: the clients here are stand-ins."""
from collections.abc import Callable
from datetime import date
from typing import Any

import pytest
from sqlalchemy import delete, func, select

from ashfall_app.db.stored.writer_tables import writer_jobs, writer_lines
from ashfall_app.db.tables import saves
from ashfall_app.db.writer_jobs import DAY_S
from ashfall_app.jobs.writer import drain
from ashfall_app.rules.schema import Opening
from ashfall_app.writer.interface import Brief, Client
from ashfall_app.writer.kinds import SHIPPED, load_kinds
from ashfall_app.writer.service import Registry, Writer
from tests.db.test_one_checkout import engine_of
from tests.game_client import GameClient
from tests.shipped_ruleset import ShippedRuleset
from tests.writer.wiring.test_writer_queueing import keep_returns, with_arrivals

TODAY = date(2026, 11, 29)


class Wrote:
    """Answers every brief with a line naming its lens and its people count."""

    def write(self, brief: Brief, stand_in: str) -> str:
        return f"wrote {brief.lens.id} for {dict(brief.facts)['people']['count']}"


class Fails:
    def write(self, brief: Brief, stand_in: str) -> str:
        raise TimeoutError("the call ran out of time")


def run(game: GameClient, opening: Opening, client: Client | None) -> int:
    return drain(engine_of(game), Writer(Registry(load_kinds(SHIPPED)), client), lambda: opening, lambda: TODAY)


def served(game: GameClient, save: int) -> list[dict[str, Any]]:
    r = game.client.post(f"/api/saves/{save}/open")
    assert r.status_code == 200, r.text
    found: list[dict[str, Any]] = r.json()["written"]
    return found


def returned(game: GameClient, rs: ShippedRuleset) -> int:
    """A save back from days 1 to 4, on which two people came on day 1 and one on day 3."""
    save = with_arrivals(game, rs, [(DAY_S + 10, 0), (DAY_S + 20, 1), (3 * DAY_S + 5, 2)])
    keep_returns(game, save, (DAY_S, 4 * DAY_S))
    return save


def rows_of(game: GameClient, save: int) -> dict[str, int]:
    with engine_of(game).connect() as conn:
        return {t.name: conn.execute(select(func.count()).select_from(t).where(t.c.save_id == save)).scalar_one()
                for t in (writer_jobs, writer_lines)}


def test_a_drained_line_is_served_on_the_next_open_and_none_before(
        game: GameClient, shipped_ruleset: ShippedRuleset, shipped_opening: Opening):
    save = returned(game, shipped_ruleset)
    assert served(game, save) == [], "before the drain the page words each day itself"
    assert run(game, shipped_opening, Wrote()) == 2
    lines = served(game, save)
    assert [(w["kind"], w["day"], w["count"]) for w in lines] == [("arrival", 1, 2), ("arrival", 3, 1)]
    assert all(w["text"].startswith("wrote ") and w["text"].endswith(f"for {w['count']}") for w in lines)
    assert rows_of(game, save) == {"writer_jobs": 0, "writer_lines": 2}


@pytest.mark.parametrize("client", [lambda: None, Fails], ids=["null writer", "failed call"])
def test_a_job_answered_by_its_stand_in_stores_nothing(
        game: GameClient, shipped_ruleset: ShippedRuleset, shipped_opening: Opening, client: Callable[[], Client | None]):
    save = returned(game, shipped_ruleset)
    assert run(game, shipped_opening, client()) == 0
    assert served(game, save) == []
    assert rows_of(game, save) == {"writer_jobs": 0, "writer_lines": 0}, "claimed, and nothing kept"


def test_jobs_and_lines_go_with_their_save(game: GameClient, shipped_ruleset: ShippedRuleset, shipped_opening: Opening):
    save = returned(game, shipped_ruleset)
    run(game, shipped_opening, Wrote())
    keep_returns(game, save, (DAY_S, 4 * DAY_S), (DAY_S * 3, DAY_S * 5))
    assert rows_of(game, save) == {"writer_jobs": 1, "writer_lines": 2}
    with engine_of(game).begin() as conn:
        conn.execute(delete(saves).where(saves.c.id == save))
    assert rows_of(game, save) == {"writer_jobs": 0, "writer_lines": 0}
