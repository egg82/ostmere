"""A mix in the queue with nothing that can run waits there, and away comes to the same as staying (991)."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import Day, Queued, QueuedMix, StoreAt
from ashfall_app.engine.core.ids import MixId, StoreId
from tests.economy.hands.test_hands import mix, town
from tests.economy.hands.queue.test_hands_queue import run
from tests.economy.hands.queue.test_queue_stuck import DRY, FED
from tests.economy.small import HOUR, OPEN, Played, through
from tests.economy.towns import units

COOK = QueuedMix(MixId("cook"), StoreAt(StoreId("meals"), units(100)))


def lined(*queue: Queued, made: Catalogue) -> Played:
    loop = town(made, mix("dig", dig=10_000), mix("cook", pot=10_000), days={PLAYER: Day(MixId("dig"))}, facts=OPEN, roots=2)
    loop.economy = replace(loop.economy, orders=replace(loop.economy.orders, queue=queue))
    return loop


@pytest.mark.parametrize("made", [DRY, FED])
@pytest.mark.parametrize("cut", [1, 2 * HOUR - 1, 2 * HOUR, 2 * HOUR + 1, 4 * HOUR, 6 * HOUR + 7])
def test_cut_anywhere_the_save_is_the_same(made: Catalogue, cut: int) -> None:
    whole, parts = (through(lined(COOK, run("rest"), COOK, made=made), at) for at in (12 * HOUR, cut))
    through(parts, 12 * HOUR)
    assert whole.now().town.economy == parts.now().town.economy
