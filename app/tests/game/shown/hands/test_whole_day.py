"""A job that has the player's whole day (design 86) is what their hands are on until it is done: nothing else gets them."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.cards import Again, ByCrew, ByParty
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy.stages import OWN_DAYS
from ashfall_app.economy.state import Mix, QueuedRun, QueuedTap, Rule
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.actions import Refusal, Send, SetQueue
from ashfall_app.game.api import act, advance
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.shown.hands.test_job_in_hand import made, ruled
from tests.story import small

CLIMB = CardId("walk")
CUT = CardId("cut")
SHED = CardId("shed")
DAY = 24 * HOUR
LASTS = DAY // 6
M = MixId("m")


def catalogue_of() -> Catalogue:
    """`walk` takes four hours and the whole day. `shed` glows, so a tap of it would cut in on a job that goes on by itself."""
    book = made()
    climb = replace(small.card("walk"), doer=ByCrew(PersonTarget(PLAYER)), stretch=OPENING,
                    inputs=(Case(ALWAYS, {OWN_DAYS: Fraction(1, 6)}),))
    shed = replace(book.cards[SHED], glows=True, again=Again.TAP)
    return replace(book, cards={**book.cards, CLIMB: climb, SHED: shed},
                   lines={**book.lines, "card:walk": (small.line("name_walk", "card:walk"),)})


def before(catalogue: Catalogue, *rules: Rule, queued: bool = True) -> Save:
    save = ruled(catalogue, *rules, active=M, on=tuple(range(len(rules))))
    orders = replace(save.economy.orders, queue=(QueuedTap(CLIMB),) if queued else ())
    return replace(save, economy=replace(save.economy, orders=orders, mixes=(Mix(M, "M", ()),)))


def started(catalogue: Catalogue) -> Save:
    save = advance(before(catalogue), catalogue, 0).save
    assert save.economy.cards[CLIMB].whole_day
    return save


@pytest.mark.parametrize(("action", "waits"), [(Send(SHED, ()), QueuedTap(SHED, taps=1)), (SetQueue((QueuedRun(CUT), QueuedTap(CLIMB)), True), QueuedRun(CUT, taps=1))],
                         ids=["a_job_that_glows", "a_line_put_in_front"])
def test_a_tap_that_would_start_something_waits_in_next(action: Send | SetQueue, waits: QueuedTap | QueuedRun) -> None:
    catalogue = catalogue_of()
    save = started(catalogue)
    got = act(save, catalogue, 0, action, save.actions)
    assert not isinstance(got, Refusal), got
    assert (got.save.economy.days[PLAYER].tap, got.save.economy.orders.queue) == (CLIMB, (QueuedTap(CLIMB, began=0), waits))


def test_a_save_that_was_stuck_in_it_comes_right_as_it_is_loaded() -> None:
    catalogue = catalogue_of()
    save = started(catalogue)
    day = replace(save.economy.days[PLAYER], tap=CUT, bars={CUT: 0})
    orders = replace(save.economy.orders, queue=(QueuedRun(CUT), QueuedTap(CLIMB), QueuedRun(CUT, 7)))
    stuck = replace(save, economy=replace(save.economy, days={PLAYER: day}, orders=orders))
    got = advance(stuck, catalogue, 0).save.economy
    assert (got.days[PLAYER].tap, got.orders.queue) == (CLIMB, (QueuedTap(CLIMB), QueuedRun(CUT, 7)))


def test_it_ends_the_same_in_one_step_and_in_many() -> None:
    catalogue = catalogue_of()
    save = started(catalogue)
    once = advance(save, catalogue, LASTS).save
    for minute in range(1, LASTS // 600 + 1):
        save = advance(save, catalogue, minute * 600).save
    assert once.economy == save.economy
    assert (once.economy.days[PLAYER].tap, once.economy.orders.queue) == (None, ())
    assert once.economy.cards[CLIMB].stage == 1


def test_the_player_is_in_no_party_that_leaves_meanwhile() -> None:
    catalogue = catalogue_of()
    away = replace(small.card("away"), stretch=OPENING, doer=ByParty((Case(ALWAYS, 1),), 1, (PLAYER,), (), ALWAYS, ()),
                   hours_out=(Case(ALWAYS, 1),))
    catalogue = replace(catalogue, cards={**catalogue.cards, away.id: away},
                        lines={**catalogue.lines, "card:away": (small.line("name_away", "card:away"),)})
    save = started(catalogue)
    got = act(save, catalogue, 0, Send(away.id, (PLAYER,)), save.actions)
    assert isinstance(got, Refusal) and [p for p, _ in got.people] == [PLAYER]
