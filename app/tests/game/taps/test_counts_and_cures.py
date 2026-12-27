"""A cure that cuts in on counted entries: what it cut goes on after it, and no count is lost, however often the player looks (SC75)."""
from dataclasses import replace
from functools import reduce

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import AmountMark, OnStore, Queued, QueuedMix, QueuedRun, QueuedTap, TapRule
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import SetQueue, SetRules
from ashfall_app.game.api import Done, act, advance
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.opening.cut_in.test_cut_in import FIRST, SECOND, at_work, has_hands
from tests.game.opening.cut_in.test_line_cures import BREW, CHOP, made, start_on

MADE = made()
ALWAYS_ON = OnStore(StoreId("fat"), False, AmountMark(units(100)), AmountMark(units(200)))
COUNTED: tuple[Queued, ...] = (QueuedTap(SECOND, times=2), QueuedRun(CHOP, times=3))


def did(save: Save, action: SetQueue | SetRules) -> Save:
    got = act(save, MADE, save.economy.time, action, save.actions)
    assert isinstance(got, Done), got
    return got.save


def cut(ruled: bool) -> Save:
    save = at_work(MADE)
    save = did(replace(save, economy=replace(save.economy, cards={}, days={PLAYER: replace(save.economy.days[PLAYER], tap=None)}, orders=replace(save.economy.orders, queue=()))),
               SetQueue(COUNTED))
    save = advance(save, MADE, save.economy.time + HOUR // 2).save
    save = did(save, SetRules(PLAYER, (TapRule(ALWAYS_ON, FIRST),))) if ruled else save
    got = start_on(save, MADE, BREW, *save.economy.orders.queue)
    assert isinstance(got, Done), got
    return got.save


@pytest.mark.parametrize("ruled", (False, True), ids=("alone", "with_a_rule"))
def test_a_cure_that_cuts_in_takes_no_count_and_one_long_absence_is_thirty_short_ones(ruled: bool) -> None:
    save = cut(ruled)
    assert has_hands(save) == BREW
    assert [entry.times for entry in save.economy.orders.queue if not isinstance(entry, QueuedMix)] == [1, 2, 3]
    start, lasts = save.economy.time, 10 * HOUR
    once = advance(save, MADE, start + lasts).save
    often = reduce(lambda s, n: advance(s, MADE, start + lasts * n // 30).save, range(1, 31), save)
    assert once.economy == often.economy and len(once.economy.orders.queue) < 3
