"""A finished card's words are told once: the page says when it has shown them, and until then they are kept."""
from dataclasses import replace

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import OPENING, PLAYER, StretchId
from ashfall_app.design.records import Screen
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.engine.core.ids import CardId, LineKey
from ashfall_app.game.actions import Send
from ashfall_app.game.api import Done, act, look, view, visit
from ashfall_app.game.page import Ended, LastVisit, Look, told
from ashfall_app.game.save import Save
from ashfall_app.story.state import Finish, Result, Said
from tests.economy.small import HOUR
from tests.game.joined import book, job, start
from tests.story.small import line

SMALL = book(job("stroll", 0, doer=ByCrew(PersonTarget(PLAYER)), stages=1))
MADE = replace(SMALL, stretches=(replace(SMALL.stretches[0], id=OPENING), *SMALL.stretches[1:]),
               screens=(Screen("screen", "season_card", ALWAYS, {}), Screen("pages", "town", ALWAYS, {"name": "the town"})),
               lines={"stroll@1": (line("s1", "stroll@1", who="telling"),)})
LATER = 2 * HOUR + 60
WORDS = frozenset({LineKey("s1")})


def finished(*more: str) -> Save:
    """The card done by a tap, with its one line, in the opening and whatever `more` has opened."""
    save = visit(start(MADE), MADE, HOUR, True).save
    save = replace(save, story=replace(save.story, opened=save.story.opened | {StretchId(x) for x in more}))
    got = act(save, MADE, HOUR, Send(CardId("stroll"), ()), save.actions)
    assert isinstance(got, Done)
    return got.save


def unheard(save: Save) -> list[bool]:
    """Of the card's ends."""
    return [e.unheard for e in view(save, MADE).ended if e.card == "stroll"]


def next_visit(save: Save) -> Save:
    return visit(save, MADE, LATER, True).save


def heard(save: Save) -> Save:
    return look(save, MADE, save.economy.time, Look(), frozenset(), WORDS)


def test_the_words_are_unheard_until_the_page_says_it_has_shown_them() -> None:
    save = finished()
    assert unheard(save) == [True]
    assert unheard(heard(save)) == [False]


def test_words_the_page_never_showed_are_told_again_the_next_visit() -> None:
    assert unheard(next_visit(finished())) == [True]


def test_words_it_showed_do_not_come_again() -> None:
    assert unheard(next_visit(heard(finished()))) == []


def test_after_the_opening_they_are_owed_too() -> None:
    save = finished("two")
    assert unheard(save) == [True] and unheard(next_visit(save)) == [True]


def test_a_line_said_again_is_the_newest_ends_to_show() -> None:
    save = finished()
    again = Ended(Result(Finish(CardId("stroll"), 1, None, 2 * HOUR), (Said(LineKey("s1"), "again", 0),)), ())
    save = replace(save, page=told(save.page, False, LastVisit(ended=(again,))))
    assert unheard(save) == [False, True]
    assert [e.at for e in view(save, MADE).ended if e.card == "stroll"] == [HOUR, 2 * HOUR]
