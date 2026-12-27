"""The cut-in on the opening's own sheets: the queue runs a line, what stands behind it is stuck, and a cure is tapped."""
from dataclasses import replace
from functools import cache

import pytest

from ashfall_app.design.ids import PLAYER, BeatId
from ashfall_app.economy.state import AmountMark, CardState, Day, OnStore, QueuedRun, QueuedTap, TapRule
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Send
from ashfall_app.game.api import Done, act, advance, new_save, visit
from ashfall_app.game.calendar import DAY
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.game.opening.player import catalogue

LINE, REST, STUCK = CardId("woodcutting"), CardId("rest"), CardId("roast_roots")
"""STUCK takes roots, and there are none and nobody brings any."""


@cache
def cut_at(second: int) -> tuple[Save, Save]:
    """The save as the line has run that long, and as the cure has cut in."""
    made = catalogue()[0]
    save = new_save(made, 7, DAY)
    stores = {**save.economy.stores, StoreId("energy"): put(units(2), 0), StoreId("fullness"): put(units(10), 0)}
    seen = {**save.story.seen, **{BeatId(b): Since(0, 1) for b in ("t_tired", "t_hungry")}}
    orders = replace(save.economy.orders, queue=(QueuedRun(LINE), QueuedTap(STUCK)))
    save = replace(save, economy=replace(save.economy, stores=stores, orders=orders, cards={CardId("knap_edge"): CardState(stage=2)}), story=replace(save.story, seen=seen))
    before = visit(save, made, second, True).save
    got = act(before, made, second, Send(REST, ()), before.actions)
    assert isinstance(got, Done), got
    return before, got.save


def test_the_cure_takes_the_hands_and_the_run_keeps_its_place_and_its_count() -> None:
    before, after = cut_at(3)
    run = before.economy.orders.queue[0]
    assert before.economy.days[PLAYER].tap == LINE and isinstance(run, QueuedRun) and run.done > 0
    assert after.economy.days[PLAYER].tap == REST
    assert after.economy.orders.queue == (QueuedTap(REST, began=0, taps=1), *before.economy.orders.queue)


@pytest.mark.parametrize("cut", [4, 12, 13, 33])
def test_the_run_goes_on_from_its_count_after_the_cure_and_the_stuck_entry_stays(cut: int) -> None:
    made, (before, after) = catalogue()[0], cut_at(3)
    done = next(e.done for e in before.economy.orders.queue if isinstance(e, QueuedRun))
    cured = next(t for t in range(4, 200) if advance(after, made, t).save.economy.cards[REST].stage == 1)
    later = advance(after, made, cured + 1).save.economy
    run = later.orders.queue[0]
    assert later.days[PLAYER].tap == LINE and isinstance(run, QueuedRun) and run.done > done
    assert later.orders.queue[1:] == (QueuedTap(STUCK),)
    assert advance(advance(after, made, cut).save, made, cured + 1).save.economy == later or cut > cured


def test_a_line_whose_rule_is_off_keeps_its_count_and_gets_no_entry() -> None:
    """The recorded play's tap at second 459. With an entry for the line at the queue's front, rows 155, 170 to 172, 189 and 190 come late."""
    made, (before, _) = catalogue()[0], cut_at(3)
    low = OnStore(StoreId("damp_wood"), False, AmountMark(0), AmountMark(units(1)))
    day = Day(None, (TapRule(low, LINE),), tap=LINE, bars={LINE: 2000})
    economy = replace(before.economy, orders=replace(before.economy.orders, queue=()), days={PLAYER: day})
    got = act(replace(before, economy=economy), made, 3, Send(REST, ()), before.actions)
    assert isinstance(got, Done), got
    after = got.save.economy
    assert (after.days[PLAYER].tap, after.days[PLAYER].bars, after.orders.queue) == (REST, {LINE: 2000}, (QueuedTap(REST, began=0, taps=1),))


def test_a_meal_that_fills_by_a_rate_of_its_own_card_cuts_in_too() -> None:
    """Its record gives nothing: what it fills is a rate that fires as the card finishes."""
    made, (before, _) = catalogue()[0], cut_at(3)
    meal = CardId("cook_roots")
    seen = {**before.story.seen, **{BeatId(b): Since(0, 1) for b in ("t_cook", "t_hungry")}}
    low = {**before.economy.stores, StoreId("fullness"): put(units(2), 3), StoreId("roots"): put(units(6), 3)}
    cards = {**before.economy.cards, CardId("strike_fire"): CardState(stage=1)}
    hungry = visit(replace(before, economy=replace(before.economy, stores=low, cards=cards), story=replace(before.story, seen=seen)), made, 4, True).save
    got = act(hungry, made, 4, Send(meal, ()), hungry.actions)
    assert isinstance(got, Done), got
    assert got.save.economy.days[PLAYER].tap == meal
