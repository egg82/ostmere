"""1100: what a started job, or the first entry of Next, waits for gathers in its pile while other things draw on the store."""
from dataclasses import replace

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import CardState, QueuedTap
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.hands.queue.test_queue_runs import replace_queue
from tests.economy.hands.test_hands import mix, town
from tests.economy.small import HOUR, Played, card, line, small
from tests.economy.test_full_stores import pile

DIG, POT, WELL = line("dig", {"stone": 4}), line("pot", {"meal": 1}, {"stone": 9}), CardId("well")


def digging(how: str, drawn: bool) -> Played:
    shares = {"dig": 5_000, "pot": 5_000} if drawn else {"dig": 5_000}
    loop = town(small(cards=(DIG, POT, card("well", {"stone": 400}))), mix("both", **shares), days={PLAYER: "both"}, stone=0)
    economy = replace(loop.economy, stores={**loop.economy.stores, StoreId("stone"): put(0, loop.economy.time)})
    if how == "started":
        economy = replace(economy, cards={**economy.cards, WELL: replace(economy.cards.get(WELL, CardState()), tapped=True)})
    loop.economy = economy
    return replace_queue(loop, QueuedTap(WELL)) if how == "next" else loop


@pytest.mark.parametrize("how", ["started", "next", "neither"])
@pytest.mark.parametrize("drawn", [True, False])
def test_gathers(how: str, drawn: bool) -> None:
    whole, steps = digging(how, drawn), digging(how, drawn)
    whole.run(72 * HOUR)
    for n in range(1, 51):
        steps.run(72 * HOUR * n // 50)
    print("CASE", how, drawn, pile(whole.economy, "well"), {k: v.start_value for k, v in whole.economy.stores.items()})
    assert (pile(whole.economy, "well"), whole.economy.stores) == (pile(steps.economy, "well"), steps.economy.stores)
    assert (pile(whole.economy, "well") > 0) is (how != "neither")
