"""EN24 to EN26 and EN12: what a visit after days away opens with."""
from dataclasses import replace

from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact, Op
from ashfall_app.design.ids import BUILT
from ashfall_app.design.records import Blank, Slot
from ashfall_app.game.visits import LookedIn
from ashfall_app.game.save import Save
from tests.story.small import TWO_ID, World, beat, both, card, catalogue, flag, line, look, names, new, owe, seen, state, with_states

HOME = Slot.RETURN


def away(days: int) -> Condition:
    return Atom(Fact.STATE, "away", Op.AT_LEAST, days)


def said(got: LookedIn) -> list[str]:
    return [x.line for x in got.home]


def test_en24_two_days_and_three() -> None:
    book = catalogue(tuple(beat(f"b{n}") for n in range(5)), (line("home", HOME, 1), line("waits", HOME, 3)))
    two, three = look(new(book), book, days=2), look(new(book), book, days=3)
    assert (said(two), names(two)) == ([], ["b0", "b1", "b2"])
    assert (said(three), names(three)) == (["home", "waits"], ["b0"])


def test_en24_a_second_return_running_plays_as_many_as_any_visit() -> None:
    book = catalogue(tuple(beat(f"b{n}") for n in range(5)), (line("home", HOME, 1),))
    for gap in (3, 7):
        first = look(new(book), book, days=gap)
        assert (names(first), names(look(first.save, book, days=gap))) == (["b0"], ["b1", "b2", "b3"])


def test_en24_the_one_is_a_cards_first() -> None:
    book = catalogue((beat("b"), beat("c", stage=("job", 1))), cards=(card("job"),))
    assert names(look(new(book), book, days=3, world=World({"job": 1}))) == ["c"]


def test_en25_each_part_from_the_latest_stretch_that_wrote_it_and_away_picks_the_version() -> None:
    new_ones = (line("new60", HOME, 1, away(60), at=TWO_ID), line("new14", HOME, 1, away(14), at=TWO_ID), line("new", HOME, 1, at=TWO_ID))
    old = (line("old", HOME, 1), replace(line("built", HOME, 2), text="{b}", blanks={"b": Blank((Case(ALWAYS, BUILT),), "")}), line("waits", HOME, 3), line("job.b", "built:job"))
    book = catalogue((beat("a"),), (*new_ones, *old), (card("job"),), second_opens=seen("a"))
    assert said(look(new(book), book, days=3)) == ["old", "waits"]
    opened = look(new(book), book).save
    for days, opener in ((3, "new"), (14, "new14"), (60, "new60")):
        assert said(look(opened, book, days=days)) == [opener, "waits"]
    assert said(look(owe(opened, "job"), book, days=3)) == ["new", "built", "waits"]
    assert said(look(owe(opened, "job", at=-1), book, days=3)) == ["new", "waits"], "told of on an earlier visit"


def test_en26_the_same_opener_never_comes_twice_running() -> None:
    book = catalogue(lines=(line("one", HOME, 1), line("two", HOME, 1), line("waits", HOME, 3)))
    save: Save = new(book)
    openers = list[str]()
    for _ in range(3):
        got = look(save, book, days=5)
        openers, save = [*openers, said(got)[0]], got.save
    assert openers == ["one", "two", "one"]


def test_en12_under_a_hush_only_what_is_waiting_is_said() -> None:
    quiet = Atom(Fact.STATE, "hush", Op.IS_NOT, "True")
    book = catalogue((beat("old", quiet), beat("sad", flag("hush"))),
                     (line("home", HOME, 1, both(quiet)), line("waits", HOME, 3)), states=(state("hush"),))
    got = look(with_states(new(book), hush=True), book, days=3)
    assert (said(got), names(got)) == (["waits"], ["sad"])
