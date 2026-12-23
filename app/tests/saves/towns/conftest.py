"""The new game over real HTTP and a real Postgres, on a small made-up catalogue. `api.view` is another item's: here it answers with one
made-up view that has the save's own time and count, and everything else is read from the row."""
from collections.abc import Callable, Iterator
from dataclasses import replace
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select, update

from ashfall_app.db.tables import towns
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.game import api
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.game.screen import View
from ashfall_app.saves.towns.service import PgTowns
from tests.api.reset.view_made import made_view
from tests.economy.small import HOUR
from tests.game.joined import start
from tests.game.test_act import MADE
from tests.game_client import GameClient

EVENING = {"second_of_day": 9 * HOUR}
"""The first dawn is 20 hours on, as `start` has it."""
SHOWN = {"kind": "scene_shown", "scene_id": "built_scene"}
NO = {"kind": "answer", "question": "ask", "answer": "no"}
YES = {"kind": "answer", "question": "ask", "answer": "yes"}


def never() -> bool:
    return False


class Town:
    def __init__(self, game: GameClient) -> None:
        self.game, self.client = game, game.client
        self.engine: Engine = game.app.state.db.engine
        self.serve()

    def serve(self, stop: Callable[[], bool] = never, catalogue: Catalogue = MADE) -> PgTowns:
        made = PgTowns(self.engine, catalogue, self.game.clock, stop_for=lambda: stop, seed=lambda: 7)
        self.game.app.state.services = replace(self.game.app.state.services, towns=made)
        return made

    def post(self, path: str, body: dict[str, Any], page: TestClient | None = None) -> Any:
        return (page or self.client).post(f"/api/town{path}", json=body)

    def act(self, action: dict[str, Any], after: int) -> Any:
        r = self.post("/act", {"after": after, "action": action})
        assert r.status_code == 200, r.text
        return r.json()

    def open(self, arriving: bool = True) -> Any:
        r = self.post("/open", {"arriving": arriving})
        assert r.status_code == 200, r.text
        return r.json()

    def begin(self) -> None:
        """A town in the state of the made-up game's own start, nine hours in."""
        r = self.post("", EVENING)
        assert r.status_code == 200, r.text
        with self.engine.begin() as conn:
            conn.execute(update(towns).values(state=encode(start(MADE, ore=20))))
        self.game.clock.tick(9 * HOUR)

    def row(self) -> tuple[int, str]:
        with self.engine.connect() as conn:
            found = conn.execute(select(towns.c.rev, towns.c.state)).one()
        return found.rev, found.state

    def save(self) -> Save:
        return decode(self.row()[1])


@pytest.fixture
def town(game: GameClient, monkeypatch: pytest.MonkeyPatch) -> Iterator[Town]:
    def view(save: Save, catalogue: Catalogue) -> View:
        return replace(made_view(), at=save.economy.time, actions=save.actions)

    monkeypatch.setattr(api, "view", view)
    yield Town(game)
