"""In the opening a player can line up taps and mixes behind what the hands do (ruling 463)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Again, ByCrew
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy.state import CardState, Day, MixRule, Otherwise, Queued, QueuedMix, QueuedTap, Rule, StoreAt, StoreLevel, TapRule
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from tests.economy.hands.test_hands import CUT, DIG, job, mix, on, town
from tests.economy.small import HOUR, OPEN, Played, small, there, through
from tests.economy.towns import units

MINE = ByCrew(PersonTarget(PLAYER))
REST = replace(job("rest", 2), stages=None, again=Again.TAP, doer=MINE, stretch=OPENING)
RACK = replace(REST, id=CardId("rack"), passes=True)
DEAR = replace(REST, id=CardId("dear"), inputs=(Case(ALWAYS, {StoreId("gold"): Fraction(1)}),))
ONCE = replace(job("once", 1), doer=MINE, stretch=OPENING)
MADE = small(cards=(DIG, replace(CUT, stretch=OPENING), REST, RACK, DEAR, ONCE))


def lined(*queue: Queued, rules: tuple[Rule, ...] = (), wood: int = 2) -> Played:
    loop = town(MADE, mix("dig", dig=10_000), mix("cut", cut=10_000), days={PLAYER: Day(mix("dig").id, rules)}, wood=wood, facts=OPEN)
    loop.economy = replace(loop.economy, orders=replace(loop.economy.orders, queue=queue))
    return loop


def run(card: str, until: int = 1) -> QueuedTap:
    return QueuedTap(CardId(card), until)


def cutting(level: int) -> QueuedMix:
    return QueuedMix(MixId("cut"), StoreAt(StoreId("wood"), units(level)))


def test_the_head_has_all_the_hands_until_its_bar_is_full_and_then_the_mix_goes_on() -> None:
    loop = through(lined(run("rest")), HOUR)
    assert on(loop) == {PLAYER: {"rest": 1}} and loop.economy.orders.queue == (run("rest"),), "it stays until its tap completes"
    through(loop, 3 * HOUR)
    assert loop.economy.orders.queue == () and there(loop.economy, "stone") == 1


def test_one_card_stands_there_twice_and_is_done_twice() -> None:
    loop = through(lined(run("rest"), run("rest", 2)), 5 * HOUR)
    assert loop.economy.cards[CardId("rest")].stage == 2 and there(loop.economy, "stone") == 1


def test_one_that_cannot_start_waits_and_nothing_overtakes_it() -> None:
    loop = through(lined(run("dear"), run("rest")), 3 * HOUR)
    assert there(loop.economy, "stone") == 3 and loop.economy.orders.queue == (run("dear"), run("rest"))


def test_one_whose_card_is_done_leaves_at_once_from_anywhere() -> None:
    loop = lined(run("dear"), run("once"))
    loop.economy = replace(loop.economy, cards={CardId("once"): CardState(stage=1)})
    assert through(loop, 1).economy.orders.queue == (run("dear"),)


def test_a_rule_that_is_on_goes_before_the_head() -> None:
    low = TapRule(StoreLevel(StoreId("wood"), False, units(2), units(3)), CardId("cut"))
    loop = through(lined(run("rest"), rules=(low,)), HOUR - 1)
    assert on(loop) == {PLAYER: {"cut": 1}} and "rest" not in loop.economy.cards
    assert on(through(loop, HOUR + 1)) == {PLAYER: {"rest": 1}}


def test_a_rule_with_a_mix_holds_the_head_back_too() -> None:
    loop = through(lined(run("rest"), run("rack"), rules=(MixRule(Otherwise(), mix("dig").id),)), 3 * HOUR)
    assert there(loop.economy, "stone") == 3 and not {"rest", "rack"} & loop.economy.cards.keys()


def test_a_mix_runs_until_its_store_is_there_and_the_players_own_comes_back() -> None:
    loop = through(lined(cutting(4), run("rest")), HOUR)
    assert on(loop) == {PLAYER: {"cut": 1}} and loop.economy.days[PLAYER].active == "dig"
    through(loop, 5 * HOUR)
    assert (there(loop.economy, "wood"), there(loop.economy, "stone")) == (4, 1) and loop.economy.orders.queue == ()


def test_a_mix_whose_store_is_there_already_leaves_at_once() -> None:
    assert through(lined(cutting(2)), 1).economy.orders.queue == ()


@pytest.mark.parametrize("cut", [1, HOUR, 2 * HOUR - 1, 2 * HOUR, 4 * HOUR, 4 * HOUR + 1, 7 * HOUR])
def test_cut_anywhere_the_save_is_the_same(cut: int) -> None:
    def begun() -> Played:
        return lined(cutting(4), run("rest"), run("rack"), run("rest", 2))
    whole, parts = through(begun(), 9 * HOUR), through(through(begun(), cut), 9 * HOUR)
    assert whole.now().town.economy == parts.now().town.economy and whole.economy.orders.queue == ()
