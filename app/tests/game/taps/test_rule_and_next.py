"""A round that a rule runs while Next asks for the job is the entry's: its count goes down, and the town goes as without it (951)."""
from functools import reduce

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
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
    return {card: pair(town, made, card, 2) for card in (WOOD, FLOOR)}


def stores(save: Save) -> dict[str, int]:
    return {store: amount_in(save.economy, store) for store in save.economy.stores}


@JOBS
def test_each_of_the_rules_rounds_takes_one_off_the_entry_and_it_goes_at_none(town: Save, made: Catalogue, card: CardId) -> None:
    save, seen = pair(town, made, card, 3)[1], [3]
    for _ in range(90):
        save = on(save, made, 300)
        left = sum(n for _, n in counts(save))
        if left != seen[-1]:
            seen.append(left)
        if not left:
            break
    assert seen == [3, 2, 1, 0]


@JOBS
def test_nothing_is_done_sooner_or_later_than_without_the_entry(pairs: dict[CardId, tuple[Save, Save]], made: Catalogue, card: CardId) -> None:
    alone, asked = pairs[card]
    seen, start = list[tuple[dict[str, int], dict[str, int]]](), asked.economy.time
    for _ in range(3):
        alone, asked = on(alone, made, HOUR // 6), on(asked, made, HOUR // 6)
        seen.append((stores(asked), stores(alone)))
    assert [got for got, _ in seen] == [pytest.approx(want, abs=2000) for _, want in seen]
    assert not counts(asked)
    again = pairs[card][1]
    many = reduce(lambda s, n: on(s, made, start + HOUR // 2 * n // 30 - s.economy.time), range(1, 31), again)
    assert stores(many) == pytest.approx(stores(on(again, made, HOUR // 2)), abs=2000)
