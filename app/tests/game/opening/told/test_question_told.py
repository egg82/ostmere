"""A question of the opening may say nothing of what follows from answering: its own words are then all it has. Every later one says it."""
import json
from dataclasses import replace
from pathlib import Path

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.build import compile_found
from ashfall_app.engine.core.ids import OfferId
from ashfall_app.game.api import view
from ashfall_app.game.views.choices import QuestionView
from ashfall_app.story.state import Asked, Since
from tests.api.reset.view_made import made_view
from tests.design.design_sheets import compiled
from tests.design.opening.opening_sheets import first_two
from tests.game.opening.player import catalogue
from tests.game.shown.test_view_small import ASH, begun, book

CART = OfferId("o_cart_opening")


def seen(told: bool) -> QuestionView:
    made = book()
    if not told:
        made = replace(made, questions={ASH: replace(made.questions[ASH], told=None)})
    save = begun(made)
    save = replace(save, story=replace(save.story, asked={ASH: Asked(Since(0, 1))}))
    (question,) = view(save, made).questions
    return question


def test_one_with_nothing_told_has_its_words_in_its_lines() -> None:
    said, bare = seen(True), seen(False)
    assert said.told and said.told not in said.lines
    assert bare.told is None and set(said.lines) < set(bare.lines) and said.told in bare.lines


def test_the_wire_sends_null() -> None:
    first = made_view().questions[0]
    sent = wire_view(replace(made_view(), questions=(replace(first, told=None, change=False), replace(first, told=None, change=True, row_line="Asked"))))
    assert (sent.questions[0].told, sent.changeable[0].told) == (None, None)


def test_the_real_openings_has_none_and_words_of_its_own() -> None:
    made = catalogue()[0]
    assert made.questions[CART].told is None and any(line.text for line in made.lines[f"card:{CART}"])


def test_a_later_question_without_it_is_a_fault() -> None:
    found = first_two()
    offers = [json.loads(line) for line in found["i-1/offers.jsonl"].splitlines()]
    name = offers[0]["id"]
    del offers[0]["told"]
    found["i-1/offers.jsonl"] = "\n".join(json.dumps(r) for r in offers)
    assert any(name in p and "told" in p for p in compile_found(found)[1])


@pytest.fixture(scope="module")
def real() -> Catalogue:
    return compiled()


def test_every_real_one_that_says_null_has_none(real: Catalogue) -> None:
    """95f. The card then draws nothing in that place (client/src/reset/questions/question.ts, `after`)."""
    sheets = Path(__file__).resolve().parents[5] / "content" / "reset" / "sheets"
    offers = (json.loads(line) for path in sheets.glob("*/offers.jsonl") for line in path.read_text(encoding="utf-8").splitlines())
    null = [o["id"] for o in offers if "told" in o and o["told"] is None]
    assert len(null) > 40 and all(real.questions[OfferId(name)].told is None for name in null)
