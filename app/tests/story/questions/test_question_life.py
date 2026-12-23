"""EN27, EN28, EN31 and EN34: when a question is asked, goes unanswered, is left and is asked once more."""
from dataclasses import replace

import pytest

from ashfall_app.design.conditions import Not
from ashfall_app.engine.core.ids import OfferId
from ashfall_app.game.visits import settled
from ashfall_app.story.state import Reply
from tests.story.questions.asking import give, gone_past, is_, is_open, left, on_screen, question, see, state_of
from tests.story.small import World, beat, both, catalogue, flag, look, new, seen, sets, state, with_states

Q = OfferId("q")


def test_en27_another_question_opening_never_takes_one_off() -> None:
    alone = both(flag("up"), Not(is_open("other")))
    for when in (alone, flag("quiet")):
        book = catalogue(questions=(question("q", when), question("other", flag("later"))),
                         states=(state("quiet", rule=alone),))
        first = look(with_states(new(book), up=True), book).save
        both_up = look(with_states(first, later=True), book, 1).save
        assert (on_screen(first), on_screen(both_up)) == (["q"], ["q", "other"])
        fresh = look(with_states(new(book), later=True), book).save
        assert on_screen(look(with_states(fresh, up=True), book, 1).save) == ["other"], "it isn't asked while the other is open"


def test_en27_it_goes_unanswered_as_its_when_stops_and_its_day_starts_again() -> None:
    book = catalogue(questions=(question("q", flag("up"), gone_past=left()),))
    save = see(look(with_states(new(book), up=True), book).save)
    gone = settled(with_states(save, up=False), book, World().seam())
    assert (on_screen(gone), gone.story.answered) == ([], {})
    back = look(with_states(gone, up=True), book, 1).save
    assert back.story.asked[Q].seen is None and back.story.answered == {}
    assert on_screen(look(see(back), book).save) == ["q"], "seen today for the first time since it came back"
    assert gone_past(see(back), book).save.story.answered[Q].reply is Reply.LEFT


@pytest.mark.parametrize(("soon", "card_seen", "days", "is_left"), [
    (False, True, 0, False), (False, True, 1, False), (False, True, 10, False), (False, False, 1, False),
    (True, True, 0, True), (True, True, 1, True), (True, True, 10, True), (True, False, 1, False)])
def test_en28_gone_past_again(soon: bool, card_seen: bool, days: int, is_left: bool) -> None:
    book = catalogue(questions=(question("q", gone_past=left(soon, sets(way="none"))),))
    save = look(new(book), book).save
    after = look(see(save) if card_seen else save, book, days).save
    assert (on_screen(after) == [], Q in after.story.answered) == (is_left, is_left)
    assert state_of(after, "way") == ("none" if is_left else None)


@pytest.mark.parametrize(("days", "is_left"), [(0, True), (1, True), (10, False)])
def test_en28_left_as_the_visit_after_the_last_it_can_be_answered_on_opens(days: int, is_left: bool) -> None:
    book = catalogue(questions=(question("q", gone_past=left()),))
    second = look(see(look(new(book), book).save), book, 1).save
    assert second.story.asked[Q].last_visit
    assert (on_screen(look(second, book, days).save) == []) == is_left


def test_en28_the_day_counts_from_when_its_card_was_seen_not_from_when_it_was_asked() -> None:
    book = catalogue(questions=(question("q", gone_past=left()),))
    save = see(look(look(new(book), book).save, book, 2).save)
    assert on_screen(gone_past(look(save, book).save, book, 0).save) == []
    assert not look(look(save, book).save, book).save.story.asked[Q].last_visit


def test_en28_just_back_is_not_the_last_visit_and_the_next_one_is() -> None:
    book = catalogue(questions=(question("q", gone_past=left()),))
    back = look(see(look(new(book), book).save), book, 10).save
    assert on_screen(back) == ["q"] and not back.story.asked[Q].last_visit
    assert on_screen(gone_past(back, book).save) == []


def test_en28_one_without_left_waits_for_ever() -> None:
    book = catalogue(questions=(question("q"),))
    save = see(look(new(book), book).save)
    for days in (1, 1, 10, 1, 1):
        save = look(save, book, days).save
    assert on_screen(save) == ["q"]


def test_en31_asked_once_more_and_leaving_that_changes_nothing() -> None:
    book = catalogue(questions=(question("q", gone_past=left(does=sets(way="none")), again=flag("twice")),))
    save, _ = give(look(new(book), book).save, book, "q", "yes")
    assert on_screen(look(save, book, 1).save) == [], "not before its `again` holds"
    second = look(with_states(save, twice=True), book, 1).save
    assert second.story.asked[Q].again
    before = second.story.answered[Q]
    passed = gone_past(see(second), book).save
    assert (on_screen(passed), state_of(passed, "q"), state_of(passed, "way")) == ([], "yes", None)
    assert replace(passed.story.answered[Q], asked_again=False) == before
    assert on_screen(look(passed, book, 1).save) == [], "there is no third asking"


def test_en31_a_second_answer_stands_in_the_firsts_place() -> None:
    book = catalogue(questions=(question("q", again=is_("q", "yes")),))
    save, _ = give(look(new(book), book).save, book, "q", "yes")
    second = look(save, book, 1).save
    assert (second.story.asked[Q].again, second.story.answered[Q].reply) == (True, Reply.YES)
    done, _ = give(second, book, "q", "no")
    assert (done.story.answered[Q].reply, state_of(done, "q"), on_screen(look(done, book, 1).save)) == (Reply.NO, "no", [])


def test_a_question_opened_by_a_scene_is_asked_in_that_visit_and_its_first_day_is_kept() -> None:
    book = catalogue((beat("a"),), questions=(question("q", both(seen("a"), Not(flag("off")))),))
    save = look(new(book), book, 1).save
    asked_on = save.story.since["q"]
    assert on_screen(save) == ["q"]
    gone = look(with_states(save, off=True), book, 2).save
    again = look(with_states(gone, off=False), book, 1).save
    assert (on_screen(gone), on_screen(again), again.story.since["q"]) == ([], ["q"], asked_on)
    assert again.story.asked[Q].first.dawn == asked_on.dawn + 3
