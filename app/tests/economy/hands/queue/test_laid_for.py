"""The build that a tile names for what its round makes is the one that gets it: of a store that a line takes by itself too, the job that was
started first (852, 863)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.limits.rooms import laid_for
from ashfall_app.economy.state import CardState, QueuedRun
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.hands.queue.test_queue_runs import replace_queue
from tests.economy.hands.test_hands import mix, town
from tests.economy.small import HOUR, Played, line, small, there, through
from tests.economy.test_full_stores import pile, waiting
from tests.economy.towns import units

DRIES = line("dries", {"dry": 1}, {"stone": 1})
assert DRIES.standing
ALONE = replace(DRIES, standing=replace(DRIES.standing, by_itself=Fraction(1)))
DIG = line("dig", {"stone": 4})


def second_first(by: str, alone: bool = True) -> Played:
    """The well was started ten seconds in, and the gate, before it in the plan, a minute in."""
    made = small(cards=(DIG, *((ALONE,) if alone else ()), waiting("gate", 40), waiting("well", 50)))
    loop = town(made, mix("both", gate=2_000, well=2_000), days={PLAYER: "both"} if by == "share" else {PLAYER: ""}, stone=5)
    economy = replace(loop.economy, time=100, stores={StoreId("stone"): put(units(5 if alone else 60), 100)},
                      tallies={**loop.economy.tallies, "aside:well": 10, "aside:gate": 60})
    if by == "tap":
        economy = replace(economy, cards={CardId(c): CardState(tapped=True) for c in ("gate", "well")})
    loop.economy = economy
    return loop


@pytest.mark.parametrize("by", ["tap", "share"])
def test_the_job_started_first_is_named_and_gets_the_round(by: str) -> None:
    loop = second_first(by)
    full = replace(loop.now().town, economy=replace(loop.economy, stores={**loop.economy.stores, StoreId("stone"): put(units(60), 100)}))
    assert laid_for(full, DIG) == "well"
    replace_queue(loop, QueuedRun(DIG.id))
    through(loop, 100 + HOUR // 4)
    assert (pile(loop.economy, "gate"), pile(loop.economy, "well")) == (0, 6), "what lay in the store, and the round's one"
    assert {n: loop.economy.tallies.get(f"aside:{n}") for n in ("gate", "well")} == {"gate": 60, "well": 10}


def test_with_no_such_line_it_is_the_first_of_the_plan() -> None:
    loop = second_first("tap", alone=False)
    assert laid_for(loop.now().town, DIG) == "gate"
    replace_queue(loop, QueuedRun(DIG.id))
    through(loop, 100 + HOUR // 4)
    assert (pile(loop.economy, "gate"), pile(loop.economy, "well"), there(loop.economy, "stone")) == (1, 0, 60)
