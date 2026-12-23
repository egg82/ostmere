"""EN29, EN30, EN32, EN33 and EN34 from the requirements' words and answer 334, by somebody who hadn't read the code."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import AddTo
from ashfall_app.design.conditions import ALWAYS, Case, Cases, Not
from ashfall_app.design.effects import Effect, On
from ashfall_app.design.ids import OutcomeId, StateId
from ashfall_app.design.records import Move
from ashfall_app.engine.core.ids import LineKey, StoreId
from ashfall_app.game.actions import Refusal, Why
from ashfall_app.story.state import Reply

from tests.story.questions.blind import ASK, World, answer, ask, book_of, left, on_screen, opened, put, reply_of, state_of, takes, visits
from tests.story.small import card, flag, held, line, owe, sets


def costs(store: str, amount: int) -> Cases[tuple[Effect, ...]]:
    return (Case(ALWAYS, takes(store, amount)),)


def test_en29_yes_no_and_left_apart() -> None:
    book = book_of(ask(answers=(answer("sure"), answer("no"), answer("not_now", refuses=True)), left=left()))
    replies = [reply_of(World().given(visits(book, 0), book, name)) for name in ("sure", "no", "not_now")]
    gone = visits(book, 1, 1, save=opened(visits(book, 0)))
    assert [*replies, reply_of(gone)] == [Reply.YES, Reply.NO, Reply.NO, Reply.LEFT]


def test_en30_there_and_back_each_at_its_own_cost_and_nothing_comes_back() -> None:
    book = book_of(ask(answers=(answer("yes", costs("wood", 5)), answer("no")),
                       changes=(answer("yes", costs("wood", 3)), answer("no", costs("wood", 1))), until=Not(flag("bar"))))
    world = World.holding(wood=20)
    save = world.given(visits(book, 0), book, "yes")
    assert world.stock("wood") == 15
    save = world.given(save, book, "no")
    assert world.stock("wood") == 14 and state_of(save, "chose") == "no"
    save = world.given(visits(book, 10, save=save), book, "yes")
    assert world.stock("wood") == 11 and state_of(save, "chose") == "yes"
    shut = put(save, book, bar=True)
    assert isinstance(world.tries(shut, book, "no"), Refusal) and world.stock("wood") == 11
    assert not world.choices(shut, book)


def test_en30_only_what_change_lists() -> None:
    book = book_of(ask(changes=(answer("no"),)))
    save = World().given(visits(book, 0), book, "no")
    assert isinstance(World().tries(save, book, "yes"), Refusal)


def test_en30_what_already_stands_is_refused_by_every_plain_value_and_never_a_plus_one() -> None:
    more = {StateId("tally"): AddTo(1)}
    book = book_of(ask(answers=(answer("yes", more=more), answer("no", more=more)),
                       changes=(answer("yes", costs("wood", 1), more), answer("no", costs("wood", 1), more))))
    world = World.holding(wood=9)
    save = world.given(visits(book, 0), book, "yes")
    assert isinstance(world.tries(save, book, "yes"), Refusal) and world.stock("wood") == 9
    assert state_of(save, "tally") == 1
    assert state_of(world.given(save, book, "no"), "tally") == 2


def test_en30_one_plain_value_that_differs_is_enough_to_make_it_a_change() -> None:
    book = book_of(ask(changes=(answer("yes", more=sets(dear=True)),)))
    save = World().given(visits(book, 0), book, "yes")
    assert state_of(World().given(save, book, "yes"), "dear") is True


def test_en32_grey_with_the_line_that_holds_or_not_there_at_all() -> None:
    greys = (Case(flag("dear"), LineKey("too_dear")), Case(flag("second"), LineKey("not_yet")))
    book = book_of(ask(answers=(answer("yes", when=flag("on"), greys=greys), answer("no"))))
    save = visits(book, 0)
    assert set(World().choices(save, book)) == {"no"}
    grey = World().choices(put(save, book, second=True), book)["yes"]
    assert not grey.can and grey.grey == "not_yet"
    assert World().choices(put(save, book, second=True, dear=True), book)["yes"].grey == "too_dear"
    said = World().tries(put(save, book, second=True), book, "yes")
    assert isinstance(said, Refusal) and said.why is Why.GREYED and said.line == "not_yet"
    assert World().choices(put(save, book, on=True), book)["yes"].can


def test_en32_a_cost_one_over_the_store_says_what_is_short() -> None:
    cost = (Case(ALWAYS, (*takes("wood", 5), *takes("ash", 2))),)
    book, world = book_of(ask(answers=(answer("yes", cost), answer("no")))), World.holding(wood=4, ash=2)
    save = visits(book, 0)
    said = world.tries(save, book, "yes")
    assert isinstance(said, Refusal) and said.why is Why.SHORT and said.short == (("wood", held(1).stock),)
    assert (world.stock("wood"), world.stock("ash")) == (4, 2)
    assert reply_of(World.holding(wood=5, ash=2).given(save, book, "yes")) is Reply.YES


@pytest.mark.parametrize("dear, spent", [(True, 5), (False, 2)])
def test_en33_the_first_case_that_holds_is_taken_once(dear: bool, spent: int) -> None:
    cost = (Case(flag("dear"), takes("wood", 5)), Case(ALWAYS, takes("wood", 2)))
    book, world = book_of(ask(answers=(answer("yes", cost), answer("no")))), World.holding(wood=20)
    save = world.given(put(visits(book, 0), book, dear=dear), book, "yes")
    assert world.stock("wood") == 20 - spent
    assert isinstance(world.tries(save, book, "yes"), Refusal)
    for days in (0, 1, 1, 10):
        save = world.look(save, book, days).save
    assert world.stock("wood") == 20 - spent


def test_en33_an_answer_gives_things() -> None:
    gives = (Move(ALWAYS, StoreId("tea"), Fraction(3), False),)
    book, world = book_of(ask(answers=(answer("yes", costs("wood", 1), gives=gives), answer("no")))), World.holding(wood=1)
    world.given(visits(book, 0), book, "yes")
    assert (world.stock("wood"), world.stock("tea")) == (0, 3)


def test_en33_hours_grey_nothing() -> None:
    book = book_of(ask(answers=(answer("yes", (Case(ALWAYS, takes("town", 9, On.HOURS)),)), answer("no"))))
    assert reply_of(World().given(visits(book, 0), book, "yes")) is Reply.YES


def test_en34_the_asked_the_change_and_the_card_shut_while_it_holds_and_come_back_after() -> None:
    barred = Not(flag("bar"))
    book = book_of(ask(when=barred, until=barred, changes=(answer("no"),), left=left()))
    asked = visits(book, 0)
    shut = visits(book, 1, 1, save=opened(put(asked, book, bar=True)))
    assert on_screen(shut) == set() and reply_of(shut) is None
    assert on_screen(visits(book, 0, save=put(shut, book, bar=False))) == {ASK}
    done = World().given(asked, book, "yes")
    assert isinstance(World().tries(put(done, book, bar=True), book, "no"), Refusal)
    assert reply_of(World().given(done, book, "no")) is Reply.NO


def test_en34_somebody_out_as_the_card_closes_is_told_of_when_they_finish() -> None:
    shutting = replace(card("job", 2), when=Not(flag("bar")))
    book = replace(book_of(ask(), lines=(line("back", "job=home"),)), cards={shutting.id: shutting})
    save = put(visits(book, 0), book, bar=True)
    got = World().look(owe(save, "job", stage=2, ended=OutcomeId("home")), book, 1)
    assert [r.finish.card for r in got.results] == ["job"]
