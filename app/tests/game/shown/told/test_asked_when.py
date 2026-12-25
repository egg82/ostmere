"""A question says how long it has waited in days, as only the day it was asked is kept (SC16)."""
from dataclasses import replace

from ashfall_app.api.game.convert import wire_view
from ashfall_app.game.api import advance, view
from ashfall_app.game.calendar import next_dawn
from ashfall_app.story.state import Asked, Since
from tests.game.shown.test_view_small import ASH, begun, book

FIVE_HOURS = 5 * 3600


def test_a_question_asked_today_has_waited_no_day_and_one_more_after_the_next_dawn() -> None:
    made = book()
    save = advance(begun(made), made, FIVE_HOURS).save
    save = replace(save, story=replace(save.story, asked={ASH: Asked(Since(save.calendar.days, 1))}))
    [asked] = wire_view(view(save, made)).questions
    assert asked.asked_days == 0
    [later] = wire_view(view(advance(save, made, next_dawn(save.calendar)).save, made)).questions
    assert later.asked_days == 1
