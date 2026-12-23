"""EN27, EN28 and EN31 from the requirements' words and answers 329 to 331, by somebody who hadn't read the code."""
import pytest

from ashfall_app.design.conditions import Atom, Condition, Fact, Not
from ashfall_app.story.state import Reply

from tests.story.questions.blind import ASK, OTHER, World, ask, book_of, left, on_screen, opened, put, reply_of, state_of, visits
from tests.story.small import both, flag, line, new, state


def is_open(question: str) -> Condition:
    return Atom(Fact.OPEN, question)


@pytest.mark.parametrize("through_a_state", [False, True])
def test_en27_another_opening_never_takes_it_off(through_a_state: bool) -> None:
    alone = Not(is_open(OTHER))
    book = book_of(ask(when=flag("calm") if through_a_state else alone), ask(OTHER, when=flag("second")),
                   states=(state("calm", rule=alone),))
    save = visits(book, 0)
    assert on_screen(save) == {ASK}
    save = visits(book, 1, save=put(save, book, second=True))
    assert on_screen(save) == {ASK, OTHER}


def test_en27_the_other_one_open_first_keeps_it_from_being_asked() -> None:
    book = book_of(ask(when=both(flag("on"), Not(is_open(OTHER)))), ask(OTHER))
    assert on_screen(visits(book, 1, save=put(visits(book, 0), book, on=True))) == {OTHER}


def test_en27_when_its_when_stops_it_is_unanswered_and_its_day_starts_again() -> None:
    book = book_of(ask(when=flag("on"), left=left()))
    save = opened(visits(book, 0, save=put(new(book), book, on=True)))
    save = put(visits(book, 1, save=save), book, on=False)
    assert on_screen(save) == set() and reply_of(save) is None and state_of(save, "went") is None
    save = visits(book, 1, save=put(save, book, on=True))
    assert on_screen(save) == {ASK}
    save = visits(book, 1, 1, save=save)
    assert on_screen(save) == {ASK}, "nobody has opened it since it came back"
    assert on_screen(visits(book, 1, save=opened(save))) == {ASK}, "visit B of its new day"
    assert reply_of(visits(book, 1, 1, save=opened(save))) is Reply.LEFT


@pytest.mark.parametrize("gap", [0, 1, 2])
def test_en28_seen_on_a_still_there_on_b_and_left_as_c_opens(gap: int) -> None:
    book = book_of(ask(left=left()), lines=(line("gone", f"{ASK}=left"),))
    second = visits(book, 1, save=opened(visits(book, 0)))
    assert on_screen(second) == {ASK} and state_of(second, "went") is None
    world = World()
    got = world.look(second, book, gap)
    assert reply_of(got.save) is Reply.LEFT and on_screen(got.save) == set() and state_of(got.save, "went") is True
    assert "gone" in [said.line for said in got.lines]


def test_en28_it_can_be_answered_on_b() -> None:
    book = book_of(ask(left=left()))
    second = visits(book, 1, save=opened(visits(book, 0)))
    assert reply_of(World().given(second, book, "yes")) is Reply.YES


def test_en28_the_same_day_is_never_b_however_often_the_page_opens() -> None:
    book = book_of(ask(left=left()))
    save = visits(book, 0, 0, 0, 0, save=opened(visits(book, 0)))
    assert on_screen(save) == {ASK}
    assert on_screen(visits(book, 1, save=save)) == {ASK}
    assert on_screen(visits(book, 1, 0, save=save)) == set()


def test_en28_a_page_that_only_stays_open_leaves_nothing() -> None:
    book, world = book_of(ask(left=left())), World()
    save = visits(book, 1, save=opened(visits(book, 0)))
    for _ in range(3):
        save = world.sit(save, book)
    assert on_screen(save) == {ASK}


def test_en28_just_back_is_never_b_and_the_visit_after_it_is() -> None:
    book = book_of(ask(left=left()))
    save = opened(visits(book, 0))
    back = visits(book, 10, save=save)
    assert back.calendar.just_back and on_screen(back) == {ASK}
    second = visits(book, 1, save=back)
    assert on_screen(second) == {ASK}
    assert reply_of(visits(book, 1, save=second)) is Reply.LEFT


def test_en28_just_back_as_c_leaves_nothing_and_the_visit_after_does() -> None:
    book = book_of(ask(left=left()))
    back = visits(book, 1, 10, save=opened(visits(book, 0)))
    assert back.calendar.just_back and on_screen(back) == {ASK}
    assert reply_of(visits(book, 0, save=back)) is Reply.LEFT


@pytest.mark.parametrize("gap", [0, 1, 10])
def test_en28_a_soon_one_is_left_as_b_opens(gap: int) -> None:
    book = book_of(ask(left=left(soon=True)))
    save = opened(visits(book, 0))
    assert on_screen(save) == {ASK}
    assert reply_of(visits(book, gap, save=save)) is Reply.LEFT


@pytest.mark.parametrize("soon", [False, True])
def test_en28_one_nobody_opened_is_never_left(soon: bool) -> None:
    book = book_of(ask(left=left(soon=soon)))
    assert on_screen(visits(book, 0, 0, 1, 1, 10, 1, 1)) == {ASK}


def test_en28_one_with_no_left_never_goes() -> None:
    book = book_of(ask(left=None))
    save = visits(book, 1, 1, 10, 1, 0, save=opened(visits(book, 0)))
    assert on_screen(save) == {ASK} and reply_of(save) is None


def test_en31_asked_once_more_and_leaving_that_changes_nothing() -> None:
    book, world = book_of(ask(left=left(), again=flag("again"))), World()
    first = world.given(visits(book, 0), book, "yes")
    assert on_screen(visits(book, 1, save=first)) == set(), "not before `again` holds"
    second = opened(visits(book, 0, save=put(first, book, again=True)))
    assert on_screen(second) == {ASK} and reply_of(second) is Reply.YES
    gone = world.look(visits(book, 1, save=second), book, 1)
    assert on_screen(gone.save) == set() and reply_of(gone.save) is Reply.YES
    assert state_of(gone.save, "went") is None and state_of(gone.save, "chose") == "yes" and not gone.lines
    assert on_screen(visits(book, 1, 1, save=gone.save)) == set(), "once more, never twice"


def test_en31_a_second_answer_takes_the_firsts_place() -> None:
    book, world = book_of(ask(again=flag("again"))), World()
    save = visits(book, 0, save=put(world.given(visits(book, 0), book, "yes"), book, again=True))
    save = visits(book, 1, 1, save=world.given(save, book, "no"))
    assert reply_of(save) is Reply.NO and state_of(save, "chose") == "no" and on_screen(save) == set()


def test_en31_a_second_asking_goes_as_its_again_stops_and_can_come_back() -> None:
    book, world = book_of(ask(left=left(), again=flag("again"))), World()
    second = opened(visits(book, 0, save=put(world.given(visits(book, 0), book, "yes"), book, again=True)))
    stopped = put(visits(book, 1, save=second), book, again=False)
    assert on_screen(stopped) == set() and reply_of(stopped) is Reply.YES and state_of(stopped, "chose") == "yes"
    back = visits(book, 1, 1, save=put(stopped, book, again=True))
    assert on_screen(back) == {ASK}, "its day for `left` starts again"
    assert reply_of(world.given(back, book, "no")) is Reply.NO
    gone = visits(book, 1, 1, save=opened(back))
    assert on_screen(gone) == set() and reply_of(gone) is Reply.YES
