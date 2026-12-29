"""A run that was cut with work done on it has the hands again before a rule's mix, as a cut tap does (ruling 463)."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import AmountMark, MixRule, OnStore, QueuedRun
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.hands.test_hands import mix, on
from tests.economy.hands.queue.test_queue_runs import FED, MADE, ONE, POTS, lined
from tests.economy.small import HOUR, Played, there, through
from tests.economy.towns import units

RULE = MixRule(OnStore(StoreId("wood"), False, AmountMark(units(10**6)), AmountMark(units(2 * 10**6))), mix("cut").id)
"""On at all times, so the hands go to its mix unless something comes first."""
HALF = HOUR * 1000
"""Half of the two hours that a run of dig or of the pot takes."""


def beside(entry: QueuedRun, made: Catalogue = MADE, bars: int = 0) -> Played:
    loop = lined(rules=(RULE,), made=made)
    day = loop.economy.days[PLAYER]
    loop.economy = replace(loop.economy, orders=replace(loop.economy.orders, queue=(entry,)),
                           days={PLAYER: replace(day, bars={CardId(entry.card): bars} if bars else {})})
    return loop


def test_a_run_with_work_done_has_the_hands_before_the_rules_mix_until_it_is_done() -> None:
    loop = through(beside(replace(ONE, done=HALF)), HOUR - 1)
    assert on(loop) == {PLAYER: {"dig": 1}}
    through(loop, 3 * HOUR)
    assert (there(loop.economy, "stone"), there(loop.economy, "wood")) == (1, 2) and loop.economy.orders.queue == ()


def test_a_run_with_nothing_done_waits_for_the_rules_mix() -> None:
    loop = through(beside(ONE), 5 * HOUR)
    assert on(loop) == {PLAYER: {"cut": 1}} and loop.economy.orders.queue == (ONE,) and "stone" not in loop.economy.stores


def test_what_a_rule_did_of_the_bar_is_work_done_on_the_run() -> None:
    loop = through(beside(ONE, bars=HALF), HOUR)
    assert (there(loop.economy, "stone"), "wood" in loop.economy.stores) == (1, False) and loop.economy.orders.queue == ()


def test_it_comes_back_once_the_stores_hold_what_the_rest_takes() -> None:
    """Two roots for half a bar, and one comes in an hour."""
    loop = through(beside(replace(POTS, done=HALF), made=FED), 2 * HOUR - 1)
    assert on(loop) == {PLAYER: {"cut": 1}}
    assert on(through(loop, 2 * HOUR)) == {PLAYER: {"pot": 1}}
    through(loop, 3 * HOUR)
    assert there(loop.economy, "meals") == 1 and on(loop) == {PLAYER: {"cut": 1}}


@pytest.mark.parametrize("cut", [1, HOUR - 1, 2 * HOUR - 1, 2 * HOUR, 2 * HOUR + 1, 3 * HOUR, 7 * HOUR + 7])
def test_cut_anywhere_the_save_is_the_same(cut: int) -> None:
    whole, parts = (through(beside(replace(POTS, done=HALF), made=FED), at) for at in (12 * HOUR, cut))
    through(parts, 12 * HOUR)
    assert whole.now().town.economy == parts.now().town.economy
