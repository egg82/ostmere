"""A round that a rule starts while Next asks for the job is the entry's: its count goes down, and the town goes as without it (951, 952)."""
from functools import reduce

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.hands.times import TIMES, WORKED
from ashfall_app.economy.state import QueuedRun, QueuedTap, TapRule
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.actions import SetQueue, SetRules
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.taps.test_a_step import FLOOR
from tests.game.taps.test_a_step import builds as builds
from tests.game.taps.test_a_step import made as made
from tests.game.taps.test_a_step import town as town
from tests.game.taps.test_a_step import whole as whole
from tests.game.taps.test_next_counts import counts
from tests.game.taps.test_next_takes_all import HOLDS
from tests.game.taps.test_tap_a_build import WOOD, did, on

JOBS = pytest.mark.parametrize("card", (WOOD, FLOOR))


def pair(town: Save, made: Catalogue, card: CardId, times: int) -> tuple[Save, Save]:
    """Under a rule on the job, without an entry of it and with one."""
    alone = on(did(town, made, SetRules(PLAYER, (TapRule(HOLDS, card),))), made, 60)
    entry = QueuedTap(card, times=times) if made.cards[card].standing is None else QueuedRun(card, times=times)
    return alone, did(alone, made, SetQueue((entry,)))


@pytest.fixture(scope="module")
def pairs(town: Save, made: Catalogue) -> dict[CardId, tuple[Save, Save]]:
    return {card: pair(town, made, card, 1) for card in (WOOD, FLOOR)}


def stores(save: Save) -> dict[str, int]:
    return {store: amount_in(save.economy, store) for store in save.economy.stores}


def rounds(save: Save, card: CardId) -> tuple[object, ...]:
    """Changes as a round or a step of the job ends."""
    return save.economy.tallies.get(WORKED + card + TIMES), save.economy.days[PLAYER].step


@JOBS
def test_a_round_under_way_as_the_entry_is_added_isnt_counted_and_each_after_it_is(town: Save, made: Catalogue, card: CardId) -> None:
    save = pair(town, made, card, 3)[1]
    was, seen = rounds(save, card), list[int]()
    for _ in range(30):
        save = on(save, made, 120)
        if rounds(save, card) != was:
            was = rounds(save, card)
            seen.append(sum(n for _, n in counts(save)))
            if not seen[-1]:
                break
    assert seen == [3, 2, 1, 0]


@JOBS
def test_nothing_is_done_sooner_or_later_than_without_the_entry(pairs: dict[CardId, tuple[Save, Save]], made: Catalogue, card: CardId) -> None:
    alone, asked = pairs[card]
    one, start = on(asked, made, HOUR // 3), asked.economy.time
    many = reduce(lambda s, n: on(s, made, start + HOUR // 3 * n // 30 - s.economy.time), range(1, 31), asked)
    assert stores(one) == pytest.approx(stores(on(alone, made, HOUR // 3)), abs=2000)
    assert stores(many) == pytest.approx(stores(one), abs=2000)
    assert not counts(one) and not counts(many)
