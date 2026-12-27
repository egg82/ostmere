"""An entry of the queue that runs a line of the mix once: all of the hands until its own count is full (ruling 463)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy.hands.line_runs import counted
from ashfall_app.economy.orders import QueueSet, ordered
from ashfall_app.economy.state import AmountMark, Day, OnStore, Queued, QueuedRun, Rule, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.hands.test_hands import CUT, DIG, POT, mix, on, town
from tests.economy.small import HOUR, OPEN, Played, rate, small, there, through
from tests.economy.towns import units


def lasting(line: Card, hours: int) -> Card:
    return replace(line, stretch=OPENING, work_hh=(Case(ALWAYS, Fraction(hours)),))


LINES = (lasting(DIG, 2), lasting(CUT, 1), lasting(POT, 2))
MADE = small(cards=LINES)
FED = small(rate("came", On.STORE, "roots", 1), cards=LINES)
ONE, POTS = QueuedRun(CardId("dig")), QueuedRun(CardId("pot"))


def lined(*queue: Queued, rules: tuple[Rule, ...] = (), made: Catalogue = MADE) -> Played:
    loop = town(made, mix("cut", cut=10_000), days={PLAYER: Day(mix("cut").id, rules)}, facts=OPEN)
    return through(replace_queue(loop, *queue), 0)


def replace_queue(loop: Played, *queue: Queued) -> Played:
    loop.economy = ordered(loop.now().town, QueueSet(queue))
    return loop


def test_it_has_all_the_hands_until_its_work_is_done_and_then_the_mix_goes_on() -> None:
    loop = through(lined(ONE), HOUR)
    assert on(loop) == {PLAYER: {"dig": 1}} and len(loop.economy.orders.queue) == 1
    through(loop, 3 * HOUR)
    assert (there(loop.economy, "stone"), there(loop.economy, "wood")) == (2, 1) and loop.economy.orders.queue == ()


def test_a_rule_that_comes_on_waits_for_the_run_and_goes_before_the_next() -> None:
    high = TapRule(OnStore(StoreId("stone"), True, AmountMark(units(1)), AmountMark(0)), CardId("cut"))
    loop = through(lined(ONE, ONE, rules=(high,)), 4 * HOUR)
    assert (there(loop.economy, "stone"), there(loop.economy, "wood")) == (2, 2) and loop.economy.orders.queue == (ONE,)


def test_a_queue_that_is_sent_again_keeps_what_was_done_and_takes_none_from_the_player() -> None:
    loop = through(lined(ONE), HOUR)
    replace_queue(loop, replace(ONE, done=5), ONE)
    assert loop.economy.orders.queue == (replace(ONE, done=HOUR * 1000), ONE)
    assert there(through(loop, 4 * HOUR + 1).economy, "stone") == 4 and loop.economy.orders.queue == ()


def test_one_under_way_cannot_be_taken_out_of_the_queue_and_ends_its_round() -> None:
    """Only a time that waits can be."""
    once = through(lined(ONE), HOUR).economy.orders.queue
    loop = replace_queue(through(lined(replace(ONE, times=2)), HOUR))
    assert loop.economy.orders.queue == once
    assert through(loop, 4 * HOUR).economy == through(lined(ONE), 4 * HOUR).economy and loop.economy.orders.queue == ()


def test_the_one_under_way_cant_be_taken_out_and_one_that_waits_can() -> None:
    """Three hands-hours of it: two are its round, and the mix has the third."""
    loop = replace_queue(through(lined(ONE, POTS), HOUR))
    assert on(loop) == {PLAYER: {"dig": 1}} and [e.card for e in loop.economy.orders.queue if isinstance(e, QueuedRun)] == ["dig"]
    through(loop, 3 * HOUR)
    assert (there(loop.economy, "stone"), there(loop.economy, "wood")) == (2, 1) and loop.economy.orders.queue == ()


def test_it_begins_once_the_stores_hold_all_that_it_takes() -> None:
    """Four roots a run, and one comes in an hour. The player looks with one there."""
    loop = through(through(lined(POTS, made=FED), HOUR), 4 * HOUR)
    assert there(loop.economy, "wood") == 4 and on(loop) == {PLAYER: {"pot": 1}}
    assert there(through(loop, 6 * HOUR).economy, "meals") == 2 and loop.economy.orders.queue == ()


def test_a_full_store_doesnt_keep_it_from_being_done() -> None:
    """The room is for one stone, and the run makes two."""
    made = small(rate("room", On.CAP, "stone", 1, Per.STANDING, Do.SET), cards=LINES)
    loop = through(lined(ONE, made=made), 3 * HOUR)
    assert (there(loop.economy, "stone"), there(loop.economy, "wood")) == (1, 1) and loop.economy.orders.queue == ()


@pytest.mark.parametrize("cut", [1, HOUR, 2 * HOUR - 1, 2 * HOUR, 3 * HOUR, 4 * HOUR + 7, 6 * HOUR, 8 * HOUR + 1])
def test_cut_anywhere_the_save_is_the_same(cut: int) -> None:
    whole, parts = (through(lined(ONE, POTS, ONE, made=FED), at) for at in (12 * HOUR, cut))
    through(parts, 12 * HOUR)
    assert whole.now().town.economy == parts.now().town.economy and whole.economy.orders.queue == ()


@pytest.mark.parametrize("cut", [1, 3, 5])
def test_a_part_of_the_hands_counts_the_same_however_it_is_cut(cut: int) -> None:
    """A seventh of the hands does no whole thousandth in a second."""
    town, each = lined(ONE).now().town, {PLAYER: {CardId("dig"): Fraction(1, 7)}}
    first = replace(town, economy=replace(counted(town, each, cut), time=cut))
    assert counted(first, each, 6).orders.queue == counted(town, each, 6).orders.queue == (replace(ONE, done=6000 // 7),)
