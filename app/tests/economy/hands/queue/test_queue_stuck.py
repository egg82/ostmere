"""What keeps an entry of the queue from starting, so that it is passed over and keeps its place (rulings 463 and 672)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact
from ashfall_app.design.effects import Do, Effect, On, Per
from ashfall_app.design.ids import PLAYER
from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.economy.state import CardState, Day, Queued, QueuedMix, QueuedRun, StoreAt
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from tests.economy.hands.test_hands import mix, on, town
from tests.economy.hands.queue.test_hands_queue import DEAR, ONCE, REST, run
from tests.economy.hands.queue.test_queue_runs import LINES
from tests.economy.levels.test_levels import leveled
from tests.economy.small import HOUR, OPEN, Played, rate, small, there, through
from tests.economy.towns import units

ROOTS = StoreId("roots")
COMES = rate("came", On.STORE, "roots", 1)
SMALL = rate("room", On.CAP, "roots", 2, Per.STANDING, Do.SET)
SOUP = replace(REST, id=CardId("soup"), inputs=(Case(ALWAYS, {ROOTS: Fraction(3)}),))
SLOW = replace(ONCE, id=CardId("slow"), passes=True)
POTS, DIGS = QueuedRun(CardId("pot")), QueuedRun(CardId("dig"))


def needing(what: Condition) -> Card:
    return replace(ONCE, id=CardId("needy"), needs={1: what})


NEEDY = needing(Atom(Fact.STATE, "roots_3"))
AFTER = needing(Atom(Fact.DONE, "once"))
ROOTS_3 = Level(Measures.STORE, "roots", False, Fraction(3), None)


def catalogue(*effects: Effect, needy: Card = NEEDY) -> Catalogue:
    return leveled(small(*effects, cards=(*LINES, REST, SLOW, DEAR, SOUP, ONCE, needy)), {"roots_3": ROOTS_3})


DRY, FED = catalogue(), catalogue(COMES)


def lined(made: Catalogue, *queue: Queued, roots: int = 0) -> Played:
    loop = town(made, mix("dig", dig=10_000), mix("cut", cut=10_000), days={PLAYER: Day(MixId("dig"))}, facts=OPEN, roots=roots)
    loop.economy = replace(loop.economy, orders=replace(loop.economy.orders, queue=queue))
    return loop


def test_a_tap_that_nothing_will_make_ready_is_passed_over_and_stays() -> None:
    loop = through(lined(DRY, run("dear"), run("rest")), HOUR)
    assert on(loop) == {PLAYER: {"rest": 1}}
    assert through(loop, 3 * HOUR).economy.orders.queue == (run("dear"),) and there(loop.economy, "stone") == 1


def test_the_one_passed_over_goes_first_again_once_it_can_start() -> None:
    """A round that is done comes off Next at once, whatever stands over it."""
    loop = through(lined(DRY, run("dear"), run("rest"), run("rest")), HOUR)
    loop.economy = replace(loop.economy, stores={**loop.economy.stores, StoreId("gold"): put(units(1), HOUR)})
    assert on(through(loop, 2 * HOUR + 1)) == {PLAYER: {"dear": 1}}
    assert loop.economy.orders.queue == (replace(run("dear"), began=0), run("rest"))
    assert on(through(loop, 4 * HOUR + 1)) == {PLAYER: {"rest": 1}} and loop.economy.orders.queue == (replace(run("rest"), began=1),)


def test_a_mix_behind_a_stuck_tap_runs_and_nothing_goes_past_the_mix() -> None:
    queue = run("dear"), QueuedMix(MixId("cut"), StoreAt(StoreId("wood"), units(4))), run("rest")
    loop = through(lined(DRY, *queue), 3 * HOUR)
    assert there(loop.economy, "wood") == 3 and loop.economy.orders.queue == queue
    there_already = run("dear"), QueuedMix(MixId("cut"), StoreAt(StoreId("wood"), 0))
    assert through(lined(DRY, *there_already), 1).economy.orders.queue == there_already[:1]


@pytest.mark.parametrize("made", [FED, DRY, catalogue(COMES, needy=AFTER)])
def test_one_with_an_unmet_need_is_passed_over_whatever_will_meet_it(made: Catalogue) -> None:
    assert on(through(lined(made, run("needy"), run("rest")), HOUR)) == {PLAYER: {"rest": 1}}


def test_one_whose_need_a_card_under_way_will_meet_leaves_the_hands_to_the_mix() -> None:
    loop = lined(catalogue(needy=needing(Atom(Fact.DONE, "slow"))), run("needy"), run("dear"))
    loop.economy = replace(loop.economy, cards={CardId("slow"): CardState(tapped=True)})
    assert on(through(loop, HOUR - 1)) == {PLAYER: {"dig": 1}}


def test_a_run_of_a_line_that_has_not_enough_is_passed_over() -> None:
    """Four roots a run. None come, there is only room for two, or they come later."""
    for made in (DRY, catalogue(COMES, SMALL), FED):
        loop = through(lined(made, POTS, DIGS), 2 * HOUR)
        assert loop.economy.orders.queue == (POTS,) and "meals" not in {s for s, n in loop.economy.stores.items() if n.start_value}


def test_one_that_is_done_leaves_though_it_could_not_start_again() -> None:
    assert through(lined(DRY, run("soup"), run("rest"), roots=3), 2 * HOUR + 1).economy.orders.queue == (replace(run("rest"), began=0),)


@pytest.mark.parametrize("made", [DRY, FED])
@pytest.mark.parametrize("cut", [1, HOUR, 2 * HOUR, 3 * HOUR - 1, 3 * HOUR, 5 * HOUR + 7])
def test_cut_anywhere_the_save_is_the_same(made: Catalogue, cut: int) -> None:
    whole, parts = (through(lined(made, run("dear"), POTS, run("soup"), run("rest"), DIGS), at) for at in (12 * HOUR, cut))
    through(parts, 12 * HOUR)
    assert whole.now().town.economy == parts.now().town.economy and len(whole.economy.orders.queue) < 5
