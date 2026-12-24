"""`on_tasks` (SC24): a card nobody can be put on that stands on Tasks while its `when` holds, with its text in sight. And a job
that leaves with parts undone isn't finished: what is told of a stage's end says so."""
from dataclasses import replace

from ashfall_app.design.cards import ByCrew, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import CardState
from ashfall_app.game.api import view
from ashfall_app.game.page import CardLook, Ended, LastVisit
from ashfall_app.game.save import Save
from ashfall_app.game.work import CardChange, CardGroup
from ashfall_app.story.state import Finish, Result
from tests.game.joined import book as joined
from tests.game.joined import start
from tests.story import small as story
from tests.story.conftest import made

__all__ = ["made"]

WHY: Card = replace(story.card("why", stages=None), doer=ByCrew(None), work_hh=())


def book(card: Card) -> Catalogue:
    return replace(joined(card), screens=(Screen("pages", "town", ALWAYS, {"name": "the town"}),))


def stands(made: Catalogue, save: Save | None = None) -> tuple[CardGroup | None, bool, tuple[CardChange, ...]]:
    card, = (c for c in view(save or start(made), made).cards if c.card == WHY.id)
    return card.group, card.in_sight, card.changes


def looked(save: Save, stage: int = 0) -> Save:
    cards = {**save.page.looked.cards, WHY.id: CardLook(stage, {}, False)}
    return replace(save, page=replace(save.page, looked=replace(save.page.looked, cards=cards)))


def test_it_is_on_tasks_with_its_text_in_sight_and_another_like_it_is_at_its_place() -> None:
    kept, said = book(WHY), book(replace(WHY, on_tasks=True))
    assert [stands(made, looked(start(made))) for made in (kept, said)] == [(None, False, ()), (CardGroup.GOAL, True, ())]


def test_it_is_news_when_what_it_says_has_moved_on() -> None:
    save = looked(start(made := book(replace(WHY, on_tasks=True))), stage=1)
    assert stands(made, save) == (CardGroup.GOAL, True, (CardChange.NEW_STAGE,))


def test_nothing_is_offered_on_it() -> None:
    made = book(replace(WHY, on_tasks=True))
    card, = (c for c in view(start(made), made).cards if c.card == WHY.id)
    assert (card.mixable, card.queue_as, card.one_tap, card.opens_at) == (False, None, None, None)


def test_one_card_of_the_sheets_does(made: Catalogue) -> None:
    assert [(c.id, c.standing, c.stages) for c in made.cards.values() if c.on_tasks] == [("wall_waits", None, None)]


def told(stage: int) -> list[bool]:
    job = story.card("job", stages=2)
    made = book(job)
    save = start(made)
    ended = Ended(Result(Finish(job.id, stage, None, 0), ()), ())
    cards = {**save.economy.cards, job.id: CardState(stage=stage)}
    save = replace(save, economy=replace(save.economy, cards=cards), page=replace(save.page, last=LastVisit(ended=(ended,))))
    return [e.left_undone for e in view(save, made).ended]


def test_a_stage_that_is_not_the_last_leaves_its_job_undone() -> None:
    assert [told(1), told(2)] == [[True], [False]]
