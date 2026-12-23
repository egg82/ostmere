"""Coming home (EN24 to EN26, rulings 310 and section 13's 4), from the requirements' words."""
from dataclasses import replace

import pytest

from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact, Not, Op
from ashfall_app.design.ids import BUILT
from ashfall_app.design.records import Blank, Line, Slot
from ashfall_app.game.visits import LookedIn
from tests.story.small import (
    TWO_ID,
    World,
    beat,
    card,
    catalogue,
    line,
    look,
    names,
    new,
    outcome,
    owe,
    state,
    with_states,
)

FIVE = tuple(beat(f"w{n}") for n in range(1, 6))
FOG = replace(state("fog"), hushes=TWO_ID)


def away(least: int) -> Condition:
    return Atom(Fact.STATE, "away", Op.AT_LEAST, least)


def home(name: str, seq: int = 1, when: Condition = ALWAYS, second: bool = False) -> Line:
    made = line(name, Slot.RETURN, seq, when)
    return replace(made, stretch=TWO_ID) if second else made


def said(got: LookedIn) -> list[str]:
    return [x.line for x in got.home]


OPENS = home("open")


@pytest.mark.parametrize(("days", "opens"), [(1, []), (2, []), (3, ["open"]), (10, ["open"])])
def test_en24_three_days_away_bring_the_coming_home_scene(days: int, opens: list[str]) -> None:
    book = catalogue((), (OPENS,))
    assert said(look(new(book), book, days)) == opens


def test_en24_ten_days_five_waiting_and_a_finished_build() -> None:
    book = catalogue((*FIVE, beat("built", stage=("hut", 1))), (OPENS,), (card("hut"),))
    done = World({"hut": 1})
    first = look(owe(new(book), "hut"), book, 10, done)
    second = look(first.save, book, 0, done)
    third = look(second.save, book, 1, done)
    assert (said(first), names(first)) == (["open"], ["built"])
    assert (said(second), names(second), names(third)) == ([], ["w1", "w2", "w3"], ["w4", "w5"])


def test_en24_two_finished_builds_bring_one_scene_after_a_return() -> None:
    book = catalogue((beat("a", stage=("hut", 1)), beat("b", stage=("shed", 1))), (OPENS,), (card("hut"), card("shed")))
    done = World({"hut": 1, "shed": 1})
    first = look(owe(owe(new(book), "hut"), "shed"), book, 5, done)
    assert (names(first), names(look(first.save, book, 0, done))) == (["a"], ["b"])


def test_en24_a_second_return_running_plays_as_many_as_any_visit() -> None:
    book = catalogue((*FIVE,), (OPENS, home("other")))
    first = look(new(book), book, 3)
    second = look(first.save, book, 3)
    assert (names(first), names(second)) == (["w1"], ["w2", "w3", "w4"])
    assert said(second) == ["other"]


def test_en24_and_en15_after_a_return_an_unread_scene_is_the_one() -> None:
    book = catalogue((beat("n", Atom(Fact.STATE, "late")), beat("u")), (OPENS,), states=(state("late"),))
    first = look(new(book), book, 1, read=False)
    second = look(with_states(first.save, late=True), book, 3, read=False)
    assert (names(second), [s.beat for s in second.save.story.unshown]) == ([], ["u"])


def test_en25_each_part_comes_from_the_latest_stretch_that_wrote_it() -> None:
    lines = (home("one.open"), home("one.wait", 3), home("two.open", second=True))
    opened, shut = catalogue((), lines, second_opens=ALWAYS), catalogue((), lines)
    assert said(look(new(opened), opened, 3)) == ["two.open", "one.wait"]
    assert said(look(new(shut), shut, 3)) == ["one.open", "one.wait"]


def test_en25_no_opener_of_an_older_stretch_stands_in() -> None:
    lines = (home("one.open"), home("one.wait", 3), home("two.open", 1, away(14), True))
    book = catalogue((), lines, second_opens=ALWAYS)
    assert said(look(new(book), book, 3)) == ["one.wait"]


@pytest.mark.parametrize(("days", "opens"), [(3, "short"), (14, "long"), (60, "longest")])
def test_en25_the_days_away_pick_the_version(days: int, opens: str) -> None:
    book = catalogue((), (home("longest", 1, away(60)), home("long", 1, away(14)), home("short")))
    first = look(new(book), book, days)
    assert (said(first), said(look(first.save, book))) == ([opens], [])


def finished(text: str) -> Line:
    return replace(home("done", 2), text=text, blanks={"what": Blank((Case(ALWAYS, BUILT),), "")})


@pytest.mark.parametrize(("text", "unfinished"), (("{what}", None), ("Before. {what} After.", "Before. After."), ("Words.", "Words.")))
def test_352_what_was_finished_is_told_on_every_return_that_leaves_it_words(text: str, unfinished: str | None) -> None:
    """A card that no `built:` line names, or none that holds, is nothing finished."""
    lines = (OPENS, finished(text), line("hut.built", "built:hut"), line("mill.built", "built:mill", when=away(60)))
    book = catalogue((), lines, (card("hut"), card("shed"), card("mill")))
    done, *nothing = (look(owe(new(book), name, at=2 * 86_400), book, 5, World({name: 1})).home for name in ("hut", "shed", "mill"))
    assert [x.text for x in done] == ["open", text.replace("{what}", "hut.built")]
    for home_lines in (*nothing, look(new(book), book, 5).home):
        assert [x.text for x in home_lines] == ["open", *([] if unfinished is None else [unfinished])]


def test_en26_equal_absences_take_turns() -> None:
    book = catalogue((), (home("first"), home("second")))
    one = look(new(book), book, 3)
    two = look(one.save, book, 3)
    assert (said(one), said(two), said(look(two.save, book, 3))) == (["first"], ["second"], ["first"])


def test_en26_a_version_with_no_words_is_no_opener() -> None:
    book = catalogue((), (replace(home("mute"), text=""), home("spoken"), home("wait", 3)))
    one = look(new(book), book, 3)
    assert (said(one), said(look(one.save, book, 3))) == (["wait"], ["wait"])


def test_en26_an_ordinary_visit_between_changes_nothing() -> None:
    book = catalogue((), (home("first"), home("second")))
    one = look(new(book), book, 3)
    day = look(one.save, book, 1)
    assert (said(day), said(look(day.save, book, 3))) == ([], ["second"])


def test_310_with_only_last_times_there_is_no_opener_and_no_older_one() -> None:
    lines = (home("one.open"), home("two.long", 1, away(14), True), home("two.open", second=True), home("two.wait", 3, second=True))
    book = catalogue((), lines, second_opens=ALWAYS)
    one = look(new(book), book, 3)
    two = look(one.save, book, 3)
    assert (said(one), said(two)) == (["two.open", "two.wait"], ["two.wait"])
    assert said(look(two.save, book, 3)) == ["two.open", "two.wait"]


def test_310_another_version_of_the_stretch_that_holds_is_taken_first() -> None:
    book = catalogue((), (home("long", 1, away(5)), home("short", 1, Not(away(5))), home("any")))
    one = look(new(book), book, 3)
    assert (said(one), said(look(one.save, book, 4))) == (["short"], ["any"])


def test_310_a_return_with_no_line_at_all_has_no_coming_home_scene() -> None:
    book = catalogue((beat("w"),), (OPENS,))
    one = look(new(book), book, 3)
    two = look(one.save, book, 3)
    assert (two.home, two.away) == ((), 3)


def test_en12_a_hushed_return_says_only_what_is_waiting_and_frees_the_opener() -> None:
    lines = (home("open", second=True), home("wait", 3, second=True), line("hut.built", "built:hut"))
    book = catalogue((), lines, (card("hut"),), (FOG,), ALWAYS)
    one = look(new(book), book, 3)
    two = look(owe(with_states(one.save, fog=True), "hut", at=5 * 86_400), book, 3, World({"hut": 1}))
    three = look(with_states(two.save, fog=False), book, 3, World({"hut": 1}))
    assert (said(one), said(two)) == (["open", "wait"], ["wait"])
    assert said(three)[:1] == ["open"]


def test_en24_what_was_left_comes_after_coming_home() -> None:
    book = catalogue((beat("w"),), (OPENS, line("hunt.r", "hunt=well")), (card("hunt", None, outcomes=(outcome("well"),)),))
    got = look(owe(new(book), "hunt", 1, "well"), book, 4)
    assert (said(got), [r.lines[0].text for r in got.results], names(got)) == (["open"], ["hunt.r"], ["w"])
