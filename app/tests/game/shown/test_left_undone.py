"""A job that leaves with parts undone isn't finished (SC24): what is told of a stage's end says so."""
from dataclasses import replace

from ashfall_app.economy.state import CardState
from ashfall_app.game.api import view
from ashfall_app.game.page import Ended, LastVisit
from ashfall_app.game.save import Save
from ashfall_app.story.state import Finish, Result
from tests.game.joined import start
from tests.game.shown.test_on_tasks import book
from tests.story import small as story

JOB = story.card("job", stages=2)


def told(stage: int) -> list[bool]:
    made = book(JOB)
    save = start(made)
    ended = Ended(Result(Finish(JOB.id, stage, None, 0), ()), ())
    cards = {**save.economy.cards, JOB.id: CardState(stage=stage)}
    save = replace(save, economy=replace(save.economy, cards=cards), page=replace(save.page, last=LastVisit(ended=(ended,))))
    return [e.left_undone for e in view(save, made).ended]


def test_a_stage_that_is_not_the_last_leaves_it_undone() -> None:
    assert [told(1), told(2)] == [[True], [False]]
