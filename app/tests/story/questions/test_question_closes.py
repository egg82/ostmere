"""EN34: what a later stretch closes, joined to the question as the compile step joins it."""
from ashfall_app.design.conditions import Not
from ashfall_app.engine.core.ids import OfferId
from ashfall_app.game.visits import settled
from ashfall_app.story import questions
from tests.story.questions.asking import give, left, on_screen, picks, question, reading, reply, see
from tests.story.small import World, both, card, catalogue, flag, line, look, new, owe, sets, with_states

OPEN = Not(flag("shut"))


def test_en34_an_open_question_a_second_asking_and_a_change_go_while_it_holds_and_come_back_after() -> None:
    book = catalogue(questions=(
        question("asked", OPEN, gone_past=left()),
        question("twice", OPEN, again=both(flag("later"), OPEN)),
        question("given", OPEN, changes=(reply("other", does=sets(way="other")),), until=OPEN)))
    save = look(new(book), book).save
    for name in ("twice", "given"):
        save, _ = give(save, book, name, "yes")
    save = see(look(with_states(save, later=True), book).save)
    assert (sorted(on_screen(save)), picks(save, book, "given")) == (["asked", "twice"], ["other"])
    shut = settled(with_states(save, shut=True), book, World().seam())
    for days in (0, 1, 1):
        shut = look(shut, book, days).save
        assert (on_screen(shut), questions.shown(reading(shut, book))) == ([], ())
    assert OfferId("asked") not in shut.story.answered, "closed is unanswered, not left"
    back = look(with_states(shut, shut=False), book, 1).save
    assert (sorted(on_screen(back)), picks(back, book, "given")) == (["asked", "twice"], ["other"])


def test_en34_whoever_was_out_as_the_card_closed_is_still_told_of() -> None:
    book = catalogue(cards=(card("job"),), lines=(line("done", "job@1"),))
    save = settled(with_states(look(new(book), book).save, shut=True), book, World().seam())
    told = look(owe(save, "job"), book, 1)
    assert [x.line for r in told.results for x in r.lines] == ["done"]
