"""A line is said once it has been on screen, and not before (ruling 572a). Each save here is one the game makes by its own visits:
the page says what it has shown with `look`, or says nothing."""
from dataclasses import replace

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import PLAYER, PersonId, StateId
from ashfall_app.design.records import Screen, Slot
from ashfall_app.game.api import look, view, visit
from ashfall_app.game.page import Look, Page
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.joined import book, job, start
from tests.story.small import flag, line, state

MAY = StateId("may")
SMALL = book(job("stroll", 0, doer=ByCrew(PersonTarget(PLAYER)), stages=1))
MADE = replace(SMALL, states={**SMALL.states, MAY: state("may")},
               screens=(Screen("screen", "season_card", ALWAYS, {}), Screen("pages", "town", ALWAYS, {"name": "the town"})),
               people={PersonId("ann"): (Case(ALWAYS, True),)},
               lines={Slot.CHATTER: (line("chat", Slot.CHATTER, when=flag("may"), who="ann"),),
                      Slot.NAG: (line("nag", Slot.NAG, when=flag("may")),)})
LATER = 2 * HOUR + 60


def may(save: Save, holds: bool) -> Save:
    return replace(save, story=replace(save.story, states={**save.story.states, MAY: holds}))


def first() -> Save:
    """A visit that tells the chatter and the nag, to a player who has met nobody."""
    return visit(may(replace(start(MADE), page=Page()), True), MADE, HOUR, True).save


def talk(save: Save) -> list[str]:
    return [str(x.line) for x in view(save, MADE).talk]


def shown(save: Save) -> Save:
    return look(save, Look(), frozenset(), frozenset(x.line for x in view(save, MADE).talk))


def next_visit(save: Save, at: int = LATER) -> Save:
    return visit(save, MADE, at, True).save


def test_talk_that_was_on_screen_is_said_for_good() -> None:
    save = next_visit(shown(first()))
    assert talk(save) == [] and {"chat", "nag"} <= save.story.said


def test_talk_that_was_never_on_screen_can_be_picked_again() -> None:
    once = first()
    assert talk(once) == ["chat", "nag"]
    assert talk(next_visit(once)) == ["chat", "nag"]


def test_it_goes_with_its_visit_where_its_when_holds_no_longer() -> None:
    save = next_visit(may(first(), False))
    assert talk(save) == [] and not {"chat", "nag"} & save.story.said
    assert talk(next_visit(may(save, True), 2 * LATER)) == ["chat", "nag"]


def test_a_look_in_the_same_visit_puts_nothing_away() -> None:
    save = visit(first(), MADE, HOUR + 60, False).save
    assert talk(save) == ["chat", "nag"] and {"chat", "nag"} <= save.story.said


def test_a_line_that_was_never_on_screen_meets_nobody() -> None:
    assert "ann" not in next_visit(may(first(), False)).page.looked.people
    assert "ann" in next_visit(may(shown(first()), False)).page.looked.people
