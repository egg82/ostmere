"""A card's own lines on both sides of the scenes its stage brought (EN22), from the requirement's words."""
from dataclasses import replace

from ashfall_app.design.conditions import ALWAYS, Condition, Not
from ashfall_app.design.ids import PersonId
from ashfall_app.design.records import Line
from ashfall_app.game.visits import LookedIn
from tests.story.small import (
    World,
    beat,
    card,
    catalogue,
    flag,
    line,
    look,
    names,
    new,
    outcome,
    owe,
    sets,
    state,
)

SET = (state("lit"),)


def late(name: str, where: str = "hut@1", seq: int = 1, when: Condition = ALWAYS) -> Line:
    return replace(line(name, where, seq, when), after_scene=True)


def told(got: LookedIn) -> list[tuple[str | None, list[str]]]:
    return [(r.after, [x.text for x in r.lines]) for r in got.results if r.lines]


def test_lines_before_a_scene_are_chosen_before_its_sets_and_those_after_it_once_they_are_set():
    lines = (line("dark", "hut@1", 1, Not(flag("lit"))), line("light", "hut@1", 1, flag("lit")), late("still", seq=2, when=Not(flag("lit"))),
             late("now", seq=2, when=flag("lit")), line("s", "a"))
    book = catalogue((beat("a", stage=("hut", 1), sets=sets(lit=True)),), lines, (card("hut"),), states=SET)
    got = look(owe(new(book), "hut"), book, world=World({"hut": 1}))
    assert (names(got), told(got)) == (["a"], [(None, ["dark"]), ("a", ["now"])])
    assert got.save.story.owed == got.save.story.worded == ()
    assert told(look(got.save, book, 1, World({"hut": 1}))) == []


def test_an_outcomes_line_after_the_scene_comes_after_it():
    book = catalogue((beat("a", stage=("hut", 1)),), (late("won", "hut=won"), line("s", "a")),
                     (replace(card("hut"), outcomes=(outcome("won"),)),))
    assert told(look(owe(new(book), "hut", ended="won"), book, world=World({"hut": 1}))) == [("a", ["won"])]


def test_with_no_scene_to_play_both_kinds_are_told_together_once():
    book = catalogue((beat("a", flag("lit"), stage=("hut", 1)),), (line("one", "hut@1"), late("two", seq=2), line("s", "a")), (card("hut"),), states=SET)
    got = look(owe(new(book), "hut"), book, world=World({"hut": 1}))
    assert (names(got), told(got)) == ([], [(None, ["one", "two"])])
    assert told(look(got.save, book, 1, World({"hut": 1}))) == []


def test_after_two_scenes_means_after_both():
    book = catalogue((beat("a", stage=("hut", 1)), beat("b", stage=("hut", 1), sets=sets(lit=True))),
                     (late("no", when=Not(flag("lit"))), late("yes", when=flag("lit")), line("s", "a"), line("t", "b")), (card("hut"),), states=SET)
    got = look(owe(new(book), "hut"), book, world=World({"hut": 1}))
    assert (names(got), told(got)) == (["a", "b"], [("b", ["yes"])])


def test_a_picked_scene_that_another_shuts_out_leaves_the_line_to_play_in_that_visit():
    book = catalogue((beat("a", sets=sets(lit=True)), beat("b", Not(flag("lit")), stage=("hut", 1))), (late("l"), line("s", "a"), line("t", "b")),
                     (card("hut"),), states=SET)
    got = look(owe(new(book), "hut"), book, world=World({"hut": 1}))
    assert (names(got), told(got)) == (["a"], [(None, ["l"])])


def test_a_scene_that_waits_doesnt_hold_the_lines_and_they_arent_told_again_with_it():
    for repeats in (False, True):
        book = catalogue((beat("a", stage=("hut", 1), who=(PersonId("ann"),), waits_for=(PersonId("ann"),), repeats=repeats),),
                         (line("one", "hut@1"), late("two", seq=2), line("s", "a")), (card("hut"), card("hunt")))
        first = look(owe(new(book), "hut"), book, world=World({"hut": 1}, {"ann": "hunt"}))
        assert (names(first), told(first)) == ([], [(None, ["one", "two"])])
        second = look(first.save, book, 1, World({"hut": 1}))
        assert (names(second), told(second), second.save.story.owed) == (["a"], [], ())
