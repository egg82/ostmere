"""Which answers reach the page (SC18): one that can't be picked says why, or nothing of it is sent."""
import json
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.engine.core.ids import AnswerId, LineKey
from ashfall_app.game.actions import Refusal, Why
from tests.api.reset.view_made import STORE, made_view

HIDDEN = "Ask the weathercock"


@pytest.mark.parametrize(("refusal", "sent"), [
    (None, True), (Refusal(Why.GREYED, line=LineKey("why_1")), True), (Refusal(Why.SHORT, short=((STORE, 4),)), True), (Refusal(Why.GREYED), False)])
def test_an_answer_with_no_reason_is_not_sent(refusal: Refusal | None, sent: bool):
    view = made_view()
    question = view.questions[0]
    odd = replace(question.answers[0], answer=AnswerId("a9"), lines=(HIDDEN,), refusal=refusal)
    said = json.dumps(wire_view(replace(view, questions=(replace(question, answers=(*question.answers, odd)),))).model_dump(mode="json"))
    assert question.answers[0].lines[0] in said
    assert (HIDDEN in said, '"a9"' in said) == (sent, sent)


@pytest.mark.parametrize(("again", "holds", "soon"), [(False, None, True), (True, None, False), (False, "The shed waits.", False)])
def test_only_a_question_that_can_be_left_is_soon(again: bool, holds: str | None, soon: bool):
    view = made_view()
    asked = replace(view.questions[0], soon=True, again=again, holds=holds)
    assert wire_view(replace(view, questions=(asked,))).questions[0].soon is soon
