"""The jobs that wait while a flag holds (`waits` of states.jsonl), and `night_now`: i-3's shut_in over the real sheets."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.checks import holding_back
from ashfall_app.design.conditions import Fact
from ashfall_app.design.ids import StateId
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from tests.game.joined import start
from tests.story.conftest import made

__all__ = ["made"]

SHUT_IN = StateId("shut_in")
def holds(save: Save, made: Catalogue, state: str) -> object:
    return facts_of(save, made, Seam()).value((Fact.STATE, state))


def at(save: Save, made: Catalogue, time: int) -> Save:
    return replace(save, economy=replace(save.economy, time=time))


def test_it_is_night_from_dusk(made: Catalogue) -> None:
    save = start(made)

    assert [bool(holds(at(save, made, t), made, "night_now")) for t in (save.economy.dusk - 1, save.economy.dusk)] == [False, True]


def test_the_compile_names_a_job_or_a_word_that_a_flag_waits_on_and_nobody_has(made: Catalogue) -> None:
    wrong = replace(made.states[SHUT_IN], waits=(CardId("no_such_card"),), waits_word="no_such_word")

    got = tuple(holding_back(replace(made, states={**made.states, SHUT_IN: wrong})))

    assert tuple(holding_back(made)) == () and [("no_such_card" in line, "no words" in line) for line in got] == [(True, False), (False, True)]
