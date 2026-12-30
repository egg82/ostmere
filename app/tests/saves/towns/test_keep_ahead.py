"""The job that plays towns forward while their players are away (saves/towns/ahead.py): what it leaves is what an open would have
made, and a request always lands."""
from collections.abc import Callable
from typing import Any

import pytest
from sqlalchemy import select, update

from ashfall_app.db.tables import towns
from ashfall_app.saves.towns import ahead, service
from tests.economy.small import HOUR

from tests.saves.towns.conftest import GAME, NO, SHOWN, Town


def _run(town: Town) -> ahead.Counts:
    return ahead.keep(town.engine, GAME, town.game.clock, 60)


def _whole_row(town: Town) -> dict[str, Any]:
    with town.engine.connect() as conn:
        return dict(conn.execute(select(towns)).mappings().one())


def test_a_town_kept_ahead_opens_as_one_that_was_left(town: Town) -> None:
    town.begin()
    left = _whole_row(town)
    for hours in (2, 11, 5, 30):
        town.game.clock.tick(hours * HOUR)
        assert _run(town).moved == 1
    kept = town.open()["view"], _whole_row(town)["state"]
    with town.engine.begin() as conn:
        conn.execute(update(towns).values(**left))
    assert (town.open()["view"], _whole_row(town)["state"]) == kept


def _first(monkeypatch: pytest.MonkeyPatch, where: Any, name: str, between: Callable[[], object]) -> list[None]:
    """`between` happens once, inside the next call of `name`: after its caller has read the row and before it writes."""
    real, calls = getattr(where, name), list[None]()

    def patched(*args: Any, **more: Any) -> Any:
        calls.append(None)
        if len(calls) == 1:
            between()
        return real(*args, **more)

    monkeypatch.setattr(where, name, patched)
    return calls


def test_a_request_and_a_run_at_once_the_request_lands(town: Town, monkeypatch: pytest.MonkeyPatch) -> None:
    town.begin()
    town.act(SHOWN, 0)
    town.game.clock.tick(2 * HOUR)
    asked = list[tuple[int, str]]()
    with monkeypatch.context() as during:
        _first(during, ahead.api, "advance", lambda: (town.open(), asked.append(town.row())))
        assert _run(town).passed == 1
    assert town.row() == asked[0]
    town.game.clock.tick(2 * HOUR)
    ran = list[ahead.Counts]()
    calls = _first(monkeypatch, service.api, "act", lambda: ran.append(_run(town)))
    assert town.act(NO, 1)["view"]["actions"] == 2
    assert (ran[0].moved, len(calls), town.save().actions) == (1, 1, 2)


def test_an_open_that_only_moves_time_leaves_an_action_beside_it_alone(town: Town, monkeypatch: pytest.MonkeyPatch) -> None:
    town.begin()
    town.act(SHOWN, 0)
    town.open()
    town.game.clock.tick(10)
    rev = town.row()[0]
    calls = _first(monkeypatch, service.api, "act", lambda: town.open(arriving=False))
    assert town.act(NO, 1)["view"]["actions"] == 2
    assert (len(calls), town.row()[0], town.save().actions) == (1, rev + 1, 2)
