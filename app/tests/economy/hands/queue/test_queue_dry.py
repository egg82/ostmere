"""A mix in the queue is handed back once a card of its own runs out of what it takes, and the player's mix goes on (ruling 463)."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import AmountMark, Day, MixRule, OnStore, Queued, QueuedMix, Rule, StoreAt
from ashfall_app.engine.core.ids import MixId, StoreId
from tests.economy.hands.test_hands import mix, on, town
from tests.economy.hands.queue.test_hands_queue import run
from tests.economy.hands.queue.test_queue_stuck import DRY, FED
from tests.economy.small import HOUR, OPEN, Played, there, through
from tests.economy.towns import units

COOK = QueuedMix(MixId("cook"), StoreAt(StoreId("meals"), units(100)))
SPARE = replace(COOK, mix=MixId("none"))
"""It has the pot too, at no share."""


def lined(*queue: Queued, own: str = "dig", rules: tuple[Rule, ...] = (), made: Catalogue = DRY) -> Played:
    mixes = mix("dig", dig=10_000), mix("cook", pot=5000, cut=5000), mix("none", pot=0, cut=10_000), mix("mine", pot=1000, dig=9000)
    loop = town(made, *mixes, days={PLAYER: Day(MixId(own), rules)}, facts=OPEN, roots=2)
    loop.economy = replace(loop.economy, orders=replace(loop.economy.orders, queue=queue))
    return loop


def test_it_is_handed_back_as_its_card_runs_dry_and_the_next_goes_on() -> None:
    """Two roots last the half of the hands two hours."""
    loop = through(lined(COOK, run("rest")), 2 * HOUR - 1)
    assert loop.economy.orders.queue == (COOK, run("rest"))
    assert on(through(loop, 2 * HOUR + 1)) == {PLAYER: {"rest": 1}} and loop.economy.orders.queue == (replace(run("rest"), began=0),)
    through(loop, 5 * HOUR)
    assert (there(loop.economy, "stone"), there(loop.economy, "meals")) == (1, 1) and not loop.economy.pauses


def test_one_whose_dry_card_the_players_own_mix_has_or_that_gives_it_no_share_goes_on() -> None:
    for loop in (lined(COOK, own="mine"), lined(SPARE)):
        assert len(through(loop, 5 * HOUR).economy.orders.queue) == 1


HOLDS = OnStore(StoreId("wood"), False, AmountMark(units(10**6)), AmountMark(units(2 * 10**6)))
"""It holds whatever there is."""


def test_one_that_a_rules_mix_holds_back_stays() -> None:
    loop = through(lined(COOK, rules=(MixRule(HOLDS, MixId("mine")),)), 30 * HOUR)
    assert loop.economy.pauses and loop.economy.orders.queue == (COOK,)


@pytest.mark.parametrize("made", [DRY, FED])
@pytest.mark.parametrize("cut", [1, 2 * HOUR - 1, 2 * HOUR, 2 * HOUR + 1, 4 * HOUR, 6 * HOUR + 7])
def test_cut_anywhere_the_save_is_the_same(made: Catalogue, cut: int) -> None:
    whole, parts = (through(lined(COOK, run("rest"), COOK, made=made), at) for at in (12 * HOUR, cut))
    through(parts, 12 * HOUR)
    assert whole.now().town.economy == parts.now().town.economy
