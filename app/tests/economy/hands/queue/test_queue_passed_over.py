"""An entry of the queue that can't start is passed over, keeps its place, and is tried first again whenever the hands come free or a
store it lacks changes. Nothing is kept aside for it (672)."""
from dataclasses import replace
from random import Random

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.cards import Wait, waits
from ashfall_app.economy.settling.free import start_turns
from ashfall_app.economy.state import AmountMark, CardState, Day, MixRule, OnStore, Otherwise, Queued, QueuedMix, QueuedRun, QueuedTap, Rule, StoreAt, TapRule
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from tests.economy.hands.test_hands import mix, on, town
from tests.economy.hands.queue.test_hands_queue import REST, cutting, run
from tests.economy.hands.queue.test_queue_runs import LINES
from tests.economy.floors.test_floors import floor
from tests.economy.hands.queue.test_queue_stuck import COMES, DRY, FED, SOUP
from tests.economy.small import HOUR, OPEN, Played, begun, small, there, through
from tests.economy.test_cards_start import FOOD, JOB, WALK, A, B, way
from tests.economy.towns import holding, units

ROOTS, WOOD = StoreId("roots"), StoreId("wood")
POTS, DIGS = QueuedRun(CardId("pot")), QueuedRun(CardId("dig"))


def lined(*queue: Queued, rules: tuple[Rule, ...] = (), roots: int = 0, fed: bool = True) -> Played:
    """`soup` takes three roots and two hours, `pot` four and two, `rest` two hours. With `fed` a root an hour comes in."""
    mixes = mix("dig", dig=10_000), mix("cut", cut=10_000), mix("pot", pot=10_000)
    loop = town(FED if fed else DRY, *mixes, days={PLAYER: Day(MixId("dig"), rules)}, facts=OPEN, roots=roots)
    loop.economy = replace(loop.economy, orders=replace(loop.economy.orders, queue=queue))
    return loop


def has(loop: Played) -> str:
    return next(iter(on(loop)[PLAYER]))


def test_one_whose_store_only_fills_is_passed_over_and_goes_first_as_the_hands_come_free() -> None:
    loop = through(lined(run("soup"), run("rest"), run("rest"), run("rest")), 1)
    assert has(loop) == "rest" and loop.economy.orders.queue[0] == run("soup")
    assert has(through(loop, 4 * HOUR - 1)) == "rest", "the store has it since the third hour, and nobody is stopped for it"
    assert has(through(loop, 4 * HOUR + 1)) == "soup" and loop.economy.orders.queue[-1] == run("rest")


def test_with_the_hands_free_it_starts_the_second_its_store_has_it() -> None:
    """Nothing else in this town turns at three roots, so its price alone has to stop the clock."""
    loop = town(small(COMES, cards=(*LINES, REST, SOUP)), mix("dig", dig=10_000), days={PLAYER: Day(MixId("dig"))}, facts=OPEN)
    loop.economy = replace(loop.economy, orders=replace(loop.economy.orders, queue=(run("soup"),)))
    assert through(loop, 5 * HOUR - 1).economy.cards[CardId("soup")].stage == 0
    assert through(loop, 5 * HOUR).economy.cards[CardId("soup")].stage == 1 and there(loop.economy, "stone") == 3


def test_with_a_floor_under_its_store_it_starts_the_second_the_store_has_its_price_and_the_floor() -> None:
    """Three roots and the one that is never taken are there at the fourth hour, and nothing else turns at four."""
    loop = town(small(COMES, floor(1, "roots"), cards=(*LINES, REST, SOUP)), mix("dig", dig=10_000),
                days={PLAYER: Day(MixId("dig"))}, facts=OPEN)
    loop.economy = replace(loop.economy, orders=replace(loop.economy.orders, queue=(run("soup"),)))
    assert through(loop, 6 * HOUR + 1).economy.cards[CardId("soup")].stage == 1


@pytest.mark.parametrize("strips", [14, 15])
def test_a_party_job_in_the_queue_turns_at_what_it_takes_to_start_with_its_food(strips: int) -> None:
    """Six strips for each of the two who go and three for the far way: the start test asks all of it, and so does the mark."""
    walk = replace(holding(strips=strips), cards={JOB: CardState(next_party=(A, B))})
    walk = replace(walk, orders=replace(walk.orders, queue=(QueuedTap(JOB),)))
    town = begun(walk, small(*FOOD, cards=(WALK,)), way("far"), out=12).now().town
    assert (Wait.PILE in waits(town, WALK)) == (strips < 15)
    assert start_turns(town) == [(StoreId("strips"), units(15))]


def test_what_the_one_ahead_takes_is_held_from_those_behind() -> None:
    """Ruling 885: the one behind could take the three roots, and the first, which waits for its four, holds them."""
    loop = through(lined(POTS, run("soup"), roots=3), HOUR // 2)
    assert there(loop.economy, "roots") * 2 == 7 and loop.economy.orders.queue == (POTS, run("soup"))
    assert has(through(loop, HOUR + 1)) == "pot"


def test_a_mix_behind_it_runs_and_gives_the_hands_up_as_it_can_start() -> None:
    loop = through(lined(run("soup"), cutting(20)), HOUR)
    assert has(loop) == "cut" and len(loop.economy.orders.queue) == 2
    assert has(through(loop, 3 * HOUR + 1)) == "soup"
    assert has(through(loop, 5 * HOUR + 1)) == "cut" and loop.economy.orders.queue == (cutting(20),)


def test_a_mix_behind_it_leaves_as_it_is_done_and_as_its_card_runs_dry() -> None:
    assert through(lined(run("dear"), cutting(2)), 2 * HOUR + 1).economy.orders.queue == (run("dear"),)
    pots = QueuedMix(MixId("pot"), StoreAt(StoreId("meals"), units(90)))
    assert through(lined(run("dear"), pots, fed=False, roots=2), 3 * HOUR).economy.orders.queue == (run("dear"),)


def test_nothing_makes_what_it_lacks_for_it() -> None:
    loop = through(lined(run("soup"), fed=False), 9 * HOUR)
    assert has(loop) == "dig" and loop.economy.orders.queue == (run("soup"),)


def rolled(seed: int) -> Played:
    roll = Random(seed)
    kinds = (run("soup"), run("soup"), run("rest"), run("rest"), run("dear"), POTS, DIGS, cutting(roll.randint(1, 6)),
             QueuedMix(MixId("pot"), StoreAt(StoreId("meals"), units(roll.randint(1, 4)))))
    low, high = sorted(roll.sample(range(1, 7), 2))
    rules: tuple[Rule, ...] = (
        TapRule(OnStore(WOOD, False, AmountMark(units(low)), AmountMark(units(high))), CardId("cut")),
        MixRule(OnStore(ROOTS, True, AmountMark(units(high)), AmountMark(units(low))), MixId("pot")),
        MixRule(OnStore(ROOTS, False, AmountMark(units(low)), AmountMark(units(high))), MixId("cut")),
        MixRule(Otherwise(), MixId("cut")))
    return lined(*roll.sample(kinds, roll.randint(2, 6)), rules=tuple(roll.sample(rules, roll.randint(0, 2))), roots=roll.randint(0, 5))


@pytest.mark.parametrize("seed", range(40))
def test_one_long_settle_is_many_short_ones(seed: int) -> None:
    whole, parts, roll = through(rolled(seed), 30 * HOUR), rolled(seed), Random(seed)
    for at in sorted({*(roll.randint(1, 30 * HOUR) for _ in range(12)), *(roll.randint(1, 29) * HOUR + roll.choice((-1, 0, 1)) for _ in range(12)), 30 * HOUR}):
        through(parts, at)
    assert whole.now().town.economy == parts.now().town.economy
