"""What the page draws as ready starts when it is tapped at that same instant, and is never put in Next in place of a start. What waits for
the hands alone goes into Next (SC75), and what waits for anything else is refused (SC23). Every line and every job that asks nothing first, over the opening's kept saves and states made of them."""
import json
from functools import cache

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.game.actions import Action, SetQueue, SetRules
from ashfall_app.game.api import Done, act
from ashfall_app.game.save import Save, decode
from tests.game.opening.late.stretches import FILE
from tests.game.opening.player import catalogue


def done(save: Save, *actions: Action) -> Save:
    for action in actions:
        got = act(save, catalogue()[0], save.economy.time, action, save.actions)
        assert isinstance(got, Done), got
        save = got.save
    return save


@cache
def kept(at: int) -> Save:
    """That save with no rule and nothing in Next."""
    (row,) = (r for r in map(json.loads, FILE.read_text(encoding="utf-8").splitlines()) if r["at"] == at)
    return done(decode(json.dumps(row["save"])), SetRules(PLAYER, ()), SetQueue(()))


@pytest.fixture(scope="session", autouse=True)
def sheets() -> None:
    """Timed apart from the checks: the first to ask compiles them."""
    catalogue()
