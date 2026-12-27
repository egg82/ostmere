"""The same job asked for several times in a row is one entry of Next with its times: each step or round takes one off (SC75)."""
from dataclasses import replace
from functools import reduce

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import Queued, QueuedMix, QueuedRun, QueuedTap, TapRule
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.actions import Send, SetQueue, SetRules
from ashfall_app.game.save import Save
from tests.game.taps.test_a_step import FLOOR, TRACK, done, freed, others
from tests.game.taps.test_next_takes_all import HOLDS
from tests.game.taps.test_tap_a_build import WOOD, did, hands, on, seen
from tests.game.taps.test_tap_a_build import made as made
from tests.game.taps.test_tap_a_build import town as town
from tests.story.conftest import made as whole

__all__ = ["made", "town", "whole"]


def counts(save: Save) -> list[tuple[str, int]]:
    return [(entry.card, entry.times) for entry in save.economy.orders.queue if not isinstance(entry, QueuedMix)]


def tap(save: Save, made: Catalogue, card: CardId) -> Save:
    """As the page does it: a build is sent, a line goes in front of the list."""
    if made.cards[card].standing is None:
        return did(save, made, Send(card, ()))
    return did(save, made, SetQueue((QueuedRun(card), *save.economy.orders.queue), True))


@pytest.mark.parametrize(("card", "every"), ((TRACK, 900), (WOOD, 150)))
def test_three_taps_read_three_two_one_and_gone(town: Save, made: Catalogue, card: CardId, every: int) -> None:
    save = tap(tap(tap(town, made, card), made, card), made, card)
    read = [seen(save, made, card).in_next]
    while save.economy.orders.queue:
        save = on(save, made, every)
        read.append(sum(n for _, n in counts(save)))
    assert list(dict.fromkeys(read)) == [3, 2, 1, 0] and save.economy.orders.queue == ()


def test_a_tap_while_the_hands_are_busy_joins_the_last_entry_or_is_a_new_one(town: Save, made: Catalogue) -> None:
    save = tap(tap(tap(tap(town, made, FLOOR), made, WOOD), made, WOOD), made, FLOOR)
    assert hands(save) == FLOOR and counts(save) == [(FLOOR, 1), (WOOD, 2), (FLOOR, 1)] and seen(save, made, FLOOR).in_next == 2


@pytest.mark.parametrize("card", (FLOOR, WOOD))
def test_a_rules_own_step_takes_none_of_the_entrys(town: Save, made: Catalogue, card: CardId) -> None:
    ruled = on(did(town, made, SetRules(PLAYER, (TapRule(HOLDS, card),))), made, 60)
    entry = QueuedTap(card) if made.cards[card].standing is None else QueuedRun(card)   # a tap would go before the rule (914)
    save = did(ruled, made, SetQueue((entry,)))
    assert counts(save) == [(card, 1)]
    later = on(save, made, 1800)
    assert counts(later) == [(card, 1)] and later != save


def test_a_sent_list_cannot_move_or_drop_what_runs_and_an_old_count_is_taken(town: Save, made: Catalogue) -> None:
    save = tap(tap(town, made, FLOOR), made, WOOD)
    assert counts(did(save, made, SetQueue((QueuedRun(WOOD), QueuedTap(FLOOR, times=5))))) == [(FLOOR, 5), (WOOD, 1)]
    assert counts(did(save, made, SetQueue(()))) == [(FLOOR, 1)] and hands(did(save, made, SetQueue(()))) == FLOOR


def test_what_an_answer_picked_stays_where_it_is(town: Save, made: Catalogue) -> None:
    picked: tuple[Queued, ...] = (QueuedTap(FLOOR, answered=True), QueuedRun(WOOD))
    save = did(replace(town, economy=replace(town.economy, orders=replace(town.economy.orders, queue=picked))), made, SetRules(PLAYER, ()))
    for sent in ((), (QueuedRun(WOOD), QueuedTap(FLOOR)), (QueuedRun(WOOD),)):
        got = did(save, made, SetQueue(sent)).economy.orders.queue
        assert isinstance(got[0], QueuedTap) and (got[0].card, got[0].answered) == (FLOOR, True)


@pytest.fixture(scope="module")
def lined(town: Save, made: Catalogue) -> list[tuple[Save, Save]]:
    """Three entries behind a floor that somebody else is on, with no rule and under one: each as it is and after one long absence."""
    save = did(others(town, made, FLOOR), made, SetQueue((QueuedTap(TRACK, times=2), QueuedRun(WOOD, times=4), QueuedTap(FLOOR, times=3))))
    return [(at, on(at, made, 30 * 1200)) for at in (save, did(save, made, SetRules(PLAYER, (TapRule(HOLDS, FLOOR),))))]


@pytest.mark.parametrize("ruled", (False, True))
def test_one_long_absence_and_thirty_short_ones_give_one_town(lined: list[tuple[Save, Save]], made: Catalogue, ruled: bool) -> None:
    save, once = lined[ruled]
    often = reduce(lambda s, _: on(s, made, 1200), range(30), save)
    assert once.economy == often.economy and done(once, FLOOR) + once.economy.cards[FLOOR].stage > 0 and counts(once) != counts(save)


def test_a_step_that_ends_leaves_its_entry_where_it_was(town: Save, made: Catalogue) -> None:
    save = did(town, made, SetQueue((QueuedTap(TRACK, times=2), QueuedRun(WOOD))))
    assert counts(freed(did(save, made, SetRules(PLAYER, (TapRule(HOLDS, FLOOR),))), made)) == [(TRACK, 1), (WOOD, 1)]
