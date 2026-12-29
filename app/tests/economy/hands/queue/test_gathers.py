"""1100 to 1103: what a started job, or the first entry of Next, waits for gathers in its pile while other things draw on the store."""
from dataclasses import replace

import pytest

from ashfall_app.design.effects import Do, On, Per
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.hands.cut_in import queued
from ashfall_app.economy.state import CardState, Queued, QueuedTap
from ashfall_app.economy.stores import amount_in, put
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.hands.queue.test_queue_runs import replace_queue
from tests.economy.hands.test_hands import mix, town
from tests.economy.small import HOUR, Played, card, line, rate, small, units
from tests.economy.test_full_stores import pile

STONE, WELL, PIT = StoreId("stone"), CardId("well"), CardId("pit")


def digging(how: str, drawn: int = 9, least: int = 0, price: int = 400) -> Played:
    """Two an hour come in. The pot can take half of `drawn`."""
    shares = {"dig": 5_000, "pot": 5_000} if drawn else {"dig": 5_000}
    kept = (rate("least", On.FLOOR, "stone", least, Per.STANDING, Do.SET),) if least else ()
    cards = line("dig", {"stone": 4}), line("pot", {"meal": 1}, {"stone": drawn or 9}), card("well", {"stone": price}), card("pit", {"stone": price})
    loop = town(small(*kept, cards=cards, stores=("stone",)), mix("both", **shares), days={PLAYER: "both"}, stone=0)
    economy = replace(loop.economy, stores={**loop.economy.stores, STONE: put(0, loop.economy.time)})
    if how == "started":
        economy = replace(economy, cards={**economy.cards, WELL: replace(economy.cards.get(WELL, CardState()), tapped=True)})
    loop.economy = economy
    return replace_queue(loop, QueuedTap(WELL), QueuedTap(PIT)) if how == "next" else loop


@pytest.mark.parametrize(("drawn", "least"), [(9, 0), (0, 0), (3, 20), (1, 20)])
@pytest.mark.parametrize("how", ["started", "next", "neither"])
def test_gathers(how: str, drawn: int, least: int) -> None:
    whole, steps = digging(how, drawn, least), digging(how, drawn, least)
    whole.run(72 * HOUR)
    for n in range(1, 51):
        steps.run(72 * HOUR * n // 50)
    assert (whole.economy.cards, whole.economy.stores) == (steps.economy.cards, steps.economy.stores)
    assert (pile(whole.economy, "well") > 0) is (how != "neither") and not pile(whole.economy, "pit")
    assert not least or amount_in(whole.economy, STONE) >= units(least), "what is kept is kept first"


def test_out_of_next_all_of_it_goes_back() -> None:
    loop = digging("next")
    loop.run(20 * HOUR)
    lies, there = pile(loop.economy, "well"), amount_in(loop.economy, STONE)
    rest: tuple[Queued, ...] = (QueuedTap(PIT),)
    after = queued(loop.now().town, rest, False)
    assert lies and not after.cards[WELL].pile and amount_in(after, STONE) == there + units(1) * lies
