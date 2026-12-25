"""SC20, SC52: a closed row says the line of `row:<offer>` that holds, else the first of its card's own; opened, the whole question as
the card asked it. No row line is shown before its offer is answered."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import PersonId, StateId
from ashfall_app.design.records import Line
from ashfall_app.engine.core.ids import AnswerId, LineKey
from ashfall_app.game.api import view
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.show.desk import desk
from ashfall_app.game.show.questions import decided
from ashfall_app.story.state import Answered, Asked, Reply, Since
from tests.game.shown.leaks import leaks
from tests.game.shown.test_view_small import ASH, begun, book
from tests.story import small

ROWS = (small.line("row_late", "row:o_ash", 1, when=small.flag("met")), small.line("row_first", "row:o_ash", 1))


def game(rows: tuple[Line, ...] = ROWS, own: bool = True) -> Catalogue:
    made = book()
    question = made.questions[ASH]
    made = replace(made, questions={ASH: replace(question, changes=(question.answers[0],), until=ALWAYS)})
    lines = dict(made.lines)
    if not own:
        lines["card:o_ash"] = tuple(x for x in lines["card:o_ash"] if x.id != "ask")
    return replace(made, lines={**lines, "row:o_ash": rows})


def answered(made: Catalogue, **states: bool) -> Save:
    save = begun(made)
    was = Answered(AnswerId("yes"), Reply.YES, Since(0, 1))
    return replace(save, story=replace(save.story, answered={ASH: was},
                                       states={**save.story.states, StateId(ASH): "yes", **{StateId(k): v for k, v in states.items()}}))


@pytest.mark.parametrize(("rows", "states", "says"), [
    (ROWS, {}, "row_first"), (ROWS, {"met": True}, "row_late"), ((), {}, "ask"), (ROWS[:1], {}, "ask")])
def test_the_closed_row_says_its_line_that_holds_else_the_first_of_the_cards_own(rows: tuple[Line, ...], states: dict[str, bool], says: str) -> None:
    made = game(rows)
    save = answered(made, **states)
    [got] = view(save, made).questions
    assert (got.change, got.row_line, got.in_full) == (True, says, ("ask",))
    [past] = decided(desk(save, made, Seam()), PersonId("ann"))
    assert (past.row_line, past.asked) == (says, ("ask",))


@pytest.mark.parametrize(("rows", "says"), [(ROWS, "row_first"), ((), "told")])
def test_a_card_with_no_line_of_its_own_opens_to_what_it_told(rows: tuple[Line, ...], says: str) -> None:
    made = game(rows, own=False)
    save = answered(made)
    [got] = view(save, made).questions
    assert (got.row_line, got.in_full, got.lines) == (says, ("told",), ())
    [past] = decided(desk(save, made, Seam()), PersonId("ann"))
    assert (past.row_line, past.asked) == (says, ("told",))


def test_an_open_question_has_no_row_line_and_the_check_of_what_may_be_shown_knows_it() -> None:
    made = game()
    save = begun(made)
    save = replace(save, story=replace(save.story, asked={ASH: Asked(Since(0, 1))}))
    got = view(save, made)
    [open_one] = got.questions
    assert (open_one.row_line, open_one.in_full) == (None, ()) and "row_first" not in repr(got) and leaks(got, save, made) == []
    early = replace(got, questions=(replace(open_one, row_line="row_first"),))
    assert leaks(early, save, made) == ["text at view.questions.row_line"]


def test_an_answered_rows_line_may_be_shown_and_counts_as_nothing_said() -> None:
    made = game()
    save = answered(made)
    got = view(save, made)
    assert leaks(got, save, made) == []
    assert leaks(got, save, game(())) == ["text at view.questions.row_line"], "with no such line, it may not"
    assert LineKey("row_first") not in save.story.said and "row_first" not in got.words
