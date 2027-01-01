"""The start-up check reads the new game's saves too: a build that can't read one never turns ready."""
import json
from dataclasses import replace
from datetime import UTC, datetime

import pytest
from sqlalchemy import Engine, insert, select, update

from ashfall_app import main
from ashfall_app.db import towns as rows
from ashfall_app.db.engine import Database
from ashfall_app.db.tables import accounts, towns
from ashfall_app.design.ids import PLAYER, BeatId, EffectId
from ashfall_app.economy.hands.days import Day
from ashfall_app.economy.state import Learned
from ashfall_app.engine.core.ids import CardId, OfferId, SkillId
from ashfall_app.game.save import Save, encode
from ashfall_app.game.versions import SAVE_FORMAT
from ashfall_app.saves.interface import Ruleset
from ashfall_app.saves.towns import ahead, check as town_check
from ashfall_app.story.state import Asked, Since
from tests.game.joined import start
from tests.game_client import GameClient
from tests.saves.towns.conftest import GAME, NO, Town

NOW = datetime(2026, 1, 1, tzinfo=UTC)
GOOD = encode(start(GAME))
BAD = json.dumps({**json.loads(GOOD), "extra": 1})
LATER = json.dumps({**json.loads(GOOD), "format": SAVE_FORMAT + 1})


def _keep(engine: Engine, *states: str) -> None:
    with engine.begin() as conn:
        for state in states:
            account = conn.execute(insert(accounts).values(created_at=NOW, last_seen_at=NOW).returning(accounts.c.id)).scalar_one()
            assert rows.begin(conn, account, rows.Written(state, 0, 0), NOW)


def _kept(engine: Engine) -> list[tuple[int, str]]:
    with engine.connect() as conn:
        return [(r.rev, r.state) for r in conn.execute(select(towns.c.rev, towns.c.state).order_by(towns.c.account_id))]


def test_every_town_is_read_in_portions_and_none_written(game: GameClient, capsys: pytest.CaptureFixture[str]) -> None:
    engine: Engine = game.app.state.db.engine
    _keep(engine, GOOD, LATER, BAD, GOOD, GOOD)
    before = _kept(engine)
    capsys.readouterr()
    done = town_check.check(engine, batch=2)
    assert (done.total, done.ok, done.failed, done.newer) == (5, 3, 1, 1)
    assert _kept(engine) == before
    out = capsys.readouterr().out
    said = [line for line in out.splitlines() if "event=towns.check" in line]
    assert len(said) == 1 and all(f in said[0] for f in ("total=5", "ok=3", "failed=1", "newer=1", "ms="))
    assert "extra" not in out


@pytest.mark.parametrize(("released", "state", "starts"), [(True, BAD, False), (True, LATER, True), (True, GOOD, True), (False, BAD, True)])
def test_a_released_build_that_cannot_read_a_town_does_not_start(game: GameClient, rs: Ruleset, monkeypatch: pytest.MonkeyPatch,
                                                                 released: bool, state: str, starts: bool) -> None:
    monkeypatch.setattr(town_check, "RELEASED", released)
    database: Database = game.app.state.db
    _keep(database.engine, state)
    if starts:
        main.wire(database, rs, game.clock)
        return
    with pytest.raises(RuntimeError, match="towns.check"):
        main.wire(database, rs, game.clock)


def _later(save: Save) -> tuple[Save, ...]:
    """The town as a later build leaves it that has one more of each kind in a released stretch."""
    economy, story, since = save.economy, save.story, Since(0, 0)
    return (replace(save, economy=replace(economy, days={PLAYER: Day(None, tap=CardId("later"))})),
            replace(save, economy=replace(economy, skills={SkillId("building"): Learned(lifts=(EffectId("later/pays/0"),))})),
            replace(save, story=replace(story, dropped=frozenset({BeatId("later")}))),
            replace(save, story=replace(story, asked={OfferId("later"): Asked(since)})))


def test_a_town_that_names_what_only_a_later_build_has_waits_for_that_build(town: Town) -> None:
    town.begin()
    for save in _later(town.save()):
        with town.engine.begin() as conn:
            conn.execute(update(towns).values(state=encode(save)))
        before = town.row()
        for asked in (town.client.get("/api/town/glance"), town.post("/open", {"arriving": True}), town.post("/act", {"after": save.actions, "action": NO})):
            assert (asked.status_code, asked.json()["code"], asked.headers["retry-after"]) == (503, "save_unavailable", "3")
        assert ahead.keep(town.engine, GAME, town.game.clock, 60).newer == 1
        assert town.row() == before
        assert not town_check.check(town.engine).bars
