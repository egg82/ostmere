"""A job that has the player's whole day (design 86) is what their hands are on until it is done: nothing else gets them."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.cards import Again, ByCrew, ByParty
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import OPENING, PLAYER, StateId
from ashfall_app.economy.stages import OWN_DAYS
from ashfall_app.economy.state import Mix, QueuedRun, QueuedTap, Rule
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.actions import Refusal, Send, SetQueue, Why
from ashfall_app.game.api import act, advance, view
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.shown.hands.test_job_in_hand import made, ruled, tap
from tests.story import small
from tests.game.joined import done_work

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


def test_it_is_what_the_hands_are_on() -> None:
    catalogue = catalogue_of()
    got = view(started(catalogue), catalogue)
    assert (got.days[0].job, got.days[0].running, got.days[0].active, got.queue.on) == ("walk", None, "m", 0)
    [card] = [c for c in got.cards if c.card == "walk"]
    assert card.ready_at == LASTS


def test_only_the_entry_under_way_says_it_has_the_whole_day() -> None:
    """The row has nothing to press by that word; the same card queued again waits like any other."""
    catalogue = catalogue_of()
    save = started(catalogue)
    orders = replace(save.economy.orders, queue=(QueuedTap(CLIMB, began=0), QueuedTap(CLIMB)))
    got = view(replace(save, economy=replace(save.economy, orders=orders)), catalogue)
    assert [(row.all_day, row.lacks) for row in got.queue.rows] == [(True, ()), (False, ())]


def test_one_that_nobody_queued_is_in_hand_too_with_an_entry_of_its_own() -> None:
    catalogue = catalogue_of()
    done = act(before(catalogue, queued=False), catalogue, 0, Send(CLIMB, ()), 0)
    assert not isinstance(done, Refusal)
    got = view(done.save, catalogue)
    assert (got.days[0].job, got.days[0].running, got.queue.on) == ("walk", None, 0)
    assert done.save.economy.orders.queue == (QueuedTap(CLIMB, began=0, taps=1),)


def test_one_that_a_rule_started_is_in_hand_with_no_entry() -> None:
    catalogue = catalogue_of()
    save = advance(before(catalogue, tap("walk"), queued=False), catalogue, 0).save
    got = view(save, catalogue)
    assert (got.days[0].job, got.days[0].running, got.queue.on, save.economy.orders.queue) == ("walk", None, None, ())


@pytest.mark.parametrize(("action", "waits"), [(Send(SHED, ()), QueuedTap(SHED, taps=1)), (SetQueue((QueuedRun(CUT), QueuedTap(CLIMB)), True), QueuedRun(CUT, taps=1))],
                         ids=["a_job_that_glows", "a_line_put_in_front"])
def test_a_tap_that_would_start_something_waits_in_next(action: Send | SetQueue, waits: QueuedTap | QueuedRun) -> None:
    catalogue = catalogue_of()
    save = started(catalogue)
    got = act(save, catalogue, 0, action, save.actions)
    assert not isinstance(got, Refusal), got
    assert (got.save.economy.days[PLAYER].tap, got.save.economy.orders.queue) == (CLIMB, (QueuedTap(CLIMB, began=0), waits))


def test_a_tap_that_only_sets_next_is_taken_and_stands_behind_it() -> None:
    catalogue = catalogue_of()
    save = started(catalogue)
    got = act(save, catalogue, 0, SetQueue((QueuedRun(CUT), QueuedTap(CLIMB))), save.actions)
    assert not isinstance(got, Refusal)
    seen = view(got.save, catalogue)
    assert (seen.days[0].job, seen.queue.on) == ("walk", 0)
    assert got.save.economy.orders.queue == (QueuedTap(CLIMB, began=0), QueuedRun(CUT))


def test_a_rule_that_comes_to_hold_is_not_latched_as_running() -> None:
    catalogue = catalogue_of()
    save = started(catalogue)
    day = replace(save.economy.days[PLAYER], rules=(tap("cut"), tap("shed")), on=(0, 1))
    save = advance(replace(save, economy=replace(save.economy, days={PLAYER: day})), catalogue, HOUR).save
    got = view(save, catalogue).days[0]
    assert (got.job, got.on, got.holding) == ("walk", None, (0, 1))
    assert not save.economy.cards.get(SHED) or not save.economy.cards[SHED].tapped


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


def test_it_keeps_the_hands_when_its_own_when_stops_holding() -> None:
    """A stage that began by day goes on through the night, though it couldn't begin then."""
    catalogue = catalogue_of()
    climb = replace(catalogue.cards[CLIMB], when=small.flag("met"))
    catalogue = replace(catalogue, cards={**catalogue.cards, CLIMB: climb})
    save = before(catalogue)
    save = advance(replace(save, story=replace(save.story, states={**save.story.states, StateId("met"): True})), catalogue, 0).save
    save = replace(save, story=replace(save.story, states={**save.story.states, StateId("met"): False}))
    got = view(save, catalogue).days[0]
    assert (got.job, got.running) == ("walk", None)
    done = act(save, catalogue, 0, Send(SHED, ()), save.actions)
    assert not isinstance(done, Refusal), done
    assert (done.save.economy.days[PLAYER].tap, done.save.economy.orders.queue) == (CLIMB, (QueuedTap(CLIMB, began=0), QueuedTap(SHED, taps=1)))


def test_the_player_is_in_no_party_that_leaves_meanwhile() -> None:
    catalogue = catalogue_of()
    away = replace(small.card("away"), stretch=OPENING, doer=ByParty((Case(ALWAYS, 1),), 1, (PLAYER,), (), ALWAYS, ()),
                   hours_out=(Case(ALWAYS, 1),))
    catalogue = replace(catalogue, cards={**catalogue.cards, away.id: away},
                        lines={**catalogue.lines, "card:away": (small.line("name_away", "card:away"),)})
    save = started(catalogue)
    got = act(save, catalogue, 0, Send(away.id, (PLAYER,)), save.actions)
    assert isinstance(got, Refusal) and [p for p, _ in got.people] == [PLAYER]


def test_the_other_jobs_wait_for_the_hands_and_can_be_put_in_next() -> None:
    """What the page makes a flat row with "When ready" alone of (SC23)."""
    catalogue = catalogue_of()
    [card] = [c for c in view(started(catalogue), catalogue).cards if c.card == SHED]
    assert card.lacks is not None and card.lacks.why is Why.BUSY
    assert (card.may_queue, card.opens_at) == (True, LASTS)


def test_its_bar_runs_over_the_hours_it_takes() -> None:
    """It has no hand-hours, so its bar is the time of it: the strip and its own row draw it from these."""
    catalogue = catalogue_of()
    save = advance(started(catalogue), catalogue, HOUR).save
    [card] = [c for c in view(save, catalogue).cards if c.card == CLIMB]
    assert (card.work, done_work(card), card.ready_at) == (LASTS, HOUR, LASTS)
