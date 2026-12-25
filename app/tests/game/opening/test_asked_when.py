"""A question says since when it has waited (SC16), from the instant it was asked."""
from dataclasses import replace

import pytest

from ashfall_app.engine.core.ids import OfferId
from ashfall_app.game.api import advance, new_save, view
from ashfall_app.game.calendar import first_dawn
from ashfall_app.story.state import Asked, Since
from tests.game.opening.test_handover import made

NOON, FIVE_HOURS = 12 * 3600, 5 * 3600


@pytest.mark.xfail(strict=True, reason="show/questions.py: asked_at is the dawn that began the asked day, 0 on day 1, as Since keeps no time")
def test_a_question_asked_this_instant_has_not_waited_for_hours() -> None:
    save = advance(new_save(made(), 7, first_dawn(NOON)), made(), FIVE_HOURS).save
    story = replace(save.story, asked={OfferId("o_cart_opening"): Asked(Since(0, 1))})
    shown = view(replace(save, story=story), made())
    (asked,) = shown.questions
    assert shown.at - asked.asked_at < 3600
