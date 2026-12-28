"""Background work that is laid a load at a time: by a tap, a rule of the player's or an entry of Next, and never by itself."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import EffectId, StateId, StretchId
from ashfall_app.economy.cardlife.hurts import up_again
from ashfall_app.economy.loads.lying import count_of, lies
from ashfall_app.economy.state import AmountMark, CardShare, Day, OnStore, QueuedRun, QueuedTap, TapRule, Trip, Hurt
from ashfall_app.economy.stores import amount_in, cap, put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import Refusal, SaveMix, Send, SetQueue, SetRules, Why
from ashfall_app.game.api import act, advance, new_save, view
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.segments import Segment
from tests.economy.small import HOUR
from tests.game.past_opening import no_needs, past_opening
from tests.game.test_start_share import MAIN, PLAYER, did, later
from tests.story.conftest import made as whole

__all__ = ["whole"]


@pytest.fixture(scope="module")
def made(whole: Catalogue) -> Catalogue:
    return no_needs(whole)

DAMP, DRY, WALL = StoreId("damp_wood"), StoreId("dry_wood"), CardId("drying_wall")
LAY = Send(WALL, ())
LOAD = HOUR // 2
"""Three at six an hour."""


@pytest.fixture(scope="module")
def start(made: Catalogue) -> Save:
    """A fresh town after the opening, with nobody on the woods."""
    save = past_opening(new_save(made, 1, 6 * HOUR), made)
    return holding(replace(save, economy=replace(save.economy, days={PLAYER: Day(None)}, mixes=())), {DAMP: 9, DRY: 0})


def holding(save: Save, stores: Mapping[StoreId, int]) -> Save:
    economy = save.economy
    return replace(save, economy=replace(economy, stores={**economy.stores, **{s: put(n * QUANTITY_SCALE, economy.time) for s, n in stores.items()}}))


def on_wall(save: Save, made: Catalogue) -> float:
    return lies(save.economy.stores, made.cards[WALL]) / QUANTITY_SCALE


def damp(save: Save) -> float:
    return amount_in(save.economy, DAMP) / QUANTITY_SCALE


def refused(save: Save, made: Catalogue, action: Send | SaveMix | SetQueue) -> Refusal:
    said = act(save, made, save.economy.time, action, save.actions)
    assert isinstance(said, Refusal)
    return said


def rule(at: int, until: int) -> SetRules:
    """Lay a load while there is less dry wood than that."""
    return SetRules(PLAYER, (TapRule(OnStore(DRY, False, AmountMark(at * QUANTITY_SCALE), AmountMark(until * QUANTITY_SCALE)), WALL),))


def test_a_tap_lays_one_load_that_runs_down_and_stops(start: Save, made: Catalogue) -> None:
    laid = did(start, made, LAY)
    assert (damp(laid), on_wall(laid, made)) == (6, 3) and laid.economy.days[PLAYER].tap is None
    assert on_wall(later(laid, made, LOAD // 3), made) == pytest.approx(2, abs=.01)
    assert on_wall(later(laid, made, LOAD + 1), made) == 0
    long_after = later(laid, made, 5 * HOUR)
    assert damp(long_after) == damp(later(start, made, 5 * HOUR)) - 3 and on_wall(long_after, made) == 0
    assert on_wall(did(later(laid, made, LOAD + 60), made, LAY), made) == 3


def test_a_second_load_and_one_of_too_little_are_refused(start: Save, made: Catalogue) -> None:
    laid = did(start, made, LAY)
    assert refused(laid, made, LAY).why is Why.GONE
    short = refused(holding(start, {DAMP: 2}), made, LAY)
    assert (short.why, short.short) == (Why.SHORT, ((DAMP, QUANTITY_SCALE),))


def test_it_is_in_no_mix_and_no_run_of_next(start: Save, made: Catalogue) -> None:
    assert refused(start, made, SaveMix(MAIN, (CardShare(WALL, 10_000),), "Main")).why is Why.GONE
    assert refused(start, made, SetQueue((QueuedRun(WALL),))).why is Why.BAD_SHAPE


def test_loads_in_next_hold_up_nothing_and_come_to_the_same_in_one_step_and_in_thirty(start: Save, made: Catalogue) -> None:
    asked = did(start, made, SetQueue((QueuedTap(WALL, times=3), QueuedRun(CardId("cut_wood"), times=2))))
    assert on_wall(asked, made) == 3 and asked.economy.days[PLAYER].tap == CardId("cut_wood")
    at_once = advance(asked, made, asked.economy.time + 2 * HOUR).save
    stepped = asked
    for _ in range(30):
        stepped = advance(stepped, made, stepped.economy.time + 2 * HOUR // 30).save
    assert at_once.economy == stepped.economy and not at_once.economy.orders.queue


@pytest.mark.parametrize("in_bed", [False, True])
def test_loads_in_next_are_laid_while_the_player_is_gone(start: Save, made: Catalogue, in_bed: bool) -> None:
    """They wait for no hands (948). The run beside them does, and waits: while the player is out, or in bed (1056)."""
    now = start.economy.time
    if in_bed:
        gone = replace(start.economy, hurts=(Hurt(PLAYER, EffectId("a_fall"), now, now + 2 * HOUR, now + 2 * HOUR),))
    else:
        walk = CardState(ends=now + 9 * HOUR, trip=Trip((PLAYER,), (), now, now + 9 * HOUR, {}))
        gone = replace(start.economy, cards={**start.economy.cards, CardId("walk_edge"): walk})
    asked = did(replace(start, economy=gone), made, SetQueue((QueuedTap(WALL, times=3), QueuedRun(CardId("cut_wood")))))
    waited = later(asked, made, 2 * HOUR)
    assert waited.economy.days[PLAYER].tap is None
    assert damp(waited) == damp(later(start, made, 2 * HOUR)) - 9 and on_wall(waited, made) == 0
    assert [entry.card for entry in waited.economy.orders.queue if isinstance(entry, QueuedTap | QueuedRun)] == ["cut_wood"]
    if in_bed:
        town = Seam.town(waited.economy, made, facts_of(waited, made, Seam()))
        up = later(replace(waited, economy=up_again(town)), made, 1)
        assert up.economy.days[PLAYER].tap == CardId("cut_wood")


def test_hurt_by_a_state_alone_is_in_bed_a_day_and_no_longer(start: Save, made: Catalogue) -> None:
    """With nobody looking in, and once: no other day is laid while the state still says hurt (1064)."""
    said = replace(start, story=replace(start.story, states={**start.story.states, StateId("player_is"): "hurt"}))
    asked = did(said, made, SetQueue((QueuedRun(CardId("cut_wood")),)))
    night = later(asked, made, 23 * HOUR)
    assert night.economy.orders.queue
    after = later(holding(night, {DAMP: 0}), made, 2 * HOUR)   # the woods are full by then, with no hands of theirs
    later_still = later(after, made, 24 * HOUR)
    for save in (after, later_still):
        assert [(hurt.since, hurt.up) for hurt in save.economy.hurts] == [(asked.economy.time, True)]
    assert not after.economy.orders.queue and after.story.states[StateId("player_is")] == "hurt"


def test_a_rule_lays_load_after_load_until_it_lets_go(start: Save, made: Catalogue) -> None:
    ruled = did(start, made, rule(2, 6))
    assert on_wall(ruled, made) == 3 and ruled.economy.days[PLAYER].tap is None
    second = later(ruled, made, LOAD + 60)
    assert second.economy.days[PLAYER].tap is None and on_wall(second, made) > 2


def test_a_rules_load_is_the_entrys_when_both_ask_for_it(start: Save, made: Catalogue) -> None:
    """Else the entry stands in Next while its own work is done (951)."""
    asked = did(did(start, made, rule(50, 60)), made, SetQueue((QueuedTap(WALL, times=2),)))
    assert not later(asked, made, 3 * LOAD + 60).economy.orders.queue
    alone = did(start, made, rule(50, 60))
    assert damp(later(asked, made, 3 * LOAD + 60)) == damp(later(alone, made, 3 * LOAD + 60)), "nothing is done sooner or later"


def test_a_rule_waits_for_a_whole_load(start: Save, made: Catalogue) -> None:
    ruled = did(holding(start, {DAMP: 2}), made, rule(2, 6))
    assert on_wall(ruled, made) == 0 and on_wall(later(ruled, made, 600), made) == 0
    assert on_wall(later(holding(ruled, {DAMP: 3}), made, 60), made) > 2


def test_a_slower_pace_acts_on_the_load_under_way(start: Save, made: Catalogue) -> None:
    laid = later(did(start, made, LAY), made, LOAD // 3)
    slow = replace(laid, story=replace(laid.story, opened=laid.story.opened | {StretchId("i-2")}, states={**laid.story.states, StateId("mary_digs"): "stone"}))
    assert on_wall(later(slow, made, LOAD // 3), made) == pytest.approx(1.25, abs=.01)


def test_a_load_waits_while_the_dry_store_is_full(start: Save, made: Catalogue) -> None:
    top = cap(Seam().town(start.economy, made, facts_of(start, made, Seam())), DRY) // QUANTITY_SCALE
    laid = holding(did(start, made, LAY), {DRY: top})   # laid with room, then filled
    waits = later(laid, made, 60)
    assert on_wall(waits, made) + amount_in(waits.economy, DRY) / QUANTITY_SCALE == pytest.approx(3 + top, abs=2)
    assert on_wall(waits, made) > 2.8


def test_the_load_is_kept_over_a_save(start: Save, made: Catalogue) -> None:
    laid = later(did(start, made, LAY), made, 600)
    assert decode(encode(laid)) == laid and count_of(made.cards[WALL]) in laid.economy.stores


def test_none_is_laid_while_the_dry_store_is_full_and_one_is_with_any_room(start: Save, made: Catalogue) -> None:
    full = holding(start, {DRY: 72})
    assert refused(full, made, LAY).why is Why.GREYED
    assert on_wall(did(full, made, rule(72, 72)), made) == 0
    assert on_wall(did(holding(start, {DRY: 71}), made, LAY), made) == 3


def test_a_load_under_way_at_the_hand_over_ends_when_its_round_was_to(made: Catalogue) -> None:
    was = new_save(made, 1, 6 * HOUR)
    round_ = CardState(work=Segment(was.economy.time, 0, 0), ends=was.economy.time + 45, paid={DAMP: 3 * QUANTITY_SCALE})
    under = replace(was, economy=replace(was.economy, cards={**was.economy.cards, CardId("lay_to_dry"): round_}))
    now = holding(past_opening(under, made), {DAMP: 9, DRY: 0})
    assert on_wall(now, made) == 0 and refused(now, made, LAY).why is Why.GONE
    after = later(now, made, 46)
    assert amount_in(after.economy, DRY) / QUANTITY_SCALE == pytest.approx(3, abs=.01) and on_wall(did(after, made, LAY), made) == 3


def test_the_view_says_which_rules_run_the_load(start: Save, made: Catalogue) -> None:
    both = SetRules(PLAYER, (*rule(2, 6).rules, *rule(50, 60).rules))

    def on(save: Save, action: SetRules | SetQueue | Send) -> tuple[int, ...]:
        return view(did(save, made, action), made).days[0].background_on

    assert on(start, both) == (0, 1)
    assert on(start, LAY) == () and on(holding(start, {DAMP: 2}), both) == ()
    assert on(holding(start, {DRY: 72}), rule(72, 72)) == ()
    assert on(did(start, made, SetQueue((QueuedTap(WALL, times=2),))), both) == ()
