"""The new game over real HTTP and a real Postgres, on a small made-up catalogue with the words that a view needs."""
from collections.abc import Callable
from dataclasses import replace
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select, update

from ashfall_app.db.tables import towns
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.records import Answer, Line, Screen
from ashfall_app.engine.core.ids import AnswerId, LineKey, OfferId
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.saves.towns.service import PgTowns
from tests.economy.small import HOUR
from tests.game.joined import start
from tests.game.test_act import MADE
from tests.game_client import GameClient
from tests.story.small import flag, line

EVENING = {"second_of_day": 9 * HOUR}
"""The first dawn is 20 hours on, as `start` has it."""
SHOWN = {"kind": "scene_shown", "scene_id": "built_scene"}
NO = {"kind": "answer", "question": "ask", "answer": "no"}
YES = {"kind": "answer", "question": "ask", "answer": "yes"}
ASK = OfferId("ask")


def never() -> bool:
    return False


def _word(kind: str, name: str) -> Screen:
    return Screen("ui-words", f"{kind}:{name}", ALWAYS, {"kind": kind, "text": f"the {name}"})


def _served() -> Catalogue:
    """test_act's game with a written name for everything in it, and a third answer that is greyed. Its reason has two versions and the
    first of them, which the record names, doesn't hold."""
    asked = MADE.questions[ASK]
    late = Answer(AnswerId("late"), (), flag("never"), (Case(ALWAYS, LineKey("late_first")),), (), (), {})
    answers = tuple(replace(a, card=(LineKey(f"button_{a.id}"),)) for a in (*asked.answers, late))
    lines = (*(line(f"name_{c}", f"card:{c}") for c in MADE.cards), line("told", "card:ask", 1),
             *(line(f"button_{a.id}", "card:ask", i) for i, a in enumerate(answers, 2)),
             line("late_first", "card:ask", 9, when=flag("never")), line("late_now", "card:ask", 9))
    where: dict[str, tuple[Line, ...]] = {k: tuple(x for x in lines if x.where == k) for k in {str(x.where) for x in lines}}
    pages = tuple(Screen("pages", p, ALWAYS, {"name": f"the {p}"}) for p in ("town", "p"))
    words = (*(_word("item", s) for s in MADE.stores), _word("person", "worker"), _word("person", "player"), _word("season", "still"), _word("state", "rate_rest"),
             *(_word("setting", s) for s in ("way",)))
    return replace(MADE, lines={**MADE.lines, **where}, line_ids=MADE.line_ids | {x.id for x in lines}, screens=(*MADE.screens, *pages, *words),
                   questions={**MADE.questions, ASK: replace(asked, answers=answers, told=LineKey("told"))})


GAME = _served()


class Town:
    def __init__(self, game: GameClient) -> None:
        self.game, self.client = game, game.client
        self.engine: Engine = game.app.state.db.engine
        self.serve()

    def serve(self, stop: Callable[[], bool] = never, catalogue: Catalogue = GAME) -> PgTowns:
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

    def reads(self, answer: Any) -> Any:
        """The page has had every line of this answer's view on screen, but the scene's, and says so."""
        view = answer["view"]
        lines = [x["line"] for x in (*view["home"], *(x for e in view["ended"] for x in e["lines"]), *view["talk"])]
        r = self.post("/look", {"card_ids": [], "question_ids": [], "page_ids": [], "note_ids": [], "other_ids": [], "talk_ids": lines})
        assert r.status_code == 204, r.text
        return answer

    def begin(self, ore: int = 20) -> None:
        """A town in the state of the made-up game's own start, nine hours in."""
        r = self.post("", EVENING)
        assert r.status_code == 200, r.text
        with self.engine.begin() as conn:
            conn.execute(update(towns).values(state=encode(start(GAME, ore=ore))))
        self.game.clock.tick(9 * HOUR)

    def row(self) -> tuple[int, str]:
        with self.engine.connect() as conn:
            found = conn.execute(select(towns.c.rev, towns.c.state)).one()
        return found.rev, found.state

    def save(self) -> Save:
        return decode(self.row()[1])


@pytest.fixture
def town(game: GameClient) -> Town:
    return Town(game)
