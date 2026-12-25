"""A rule's line that can't go on is passed over, and it goes on from its count once it can (ruling 462)."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import On
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import AmountMark, Day, OnStore, Queued, QueuedRun, Rule, TapRule
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.hands.test_hands import CUT, DIG, POT, mix, on, town
from tests.economy.hands.queue.test_queue_runs import lasting, replace_queue
from tests.economy.small import HOUR, OPEN, Played, rate, small, there, through
from tests.economy.towns import units

LINES = (lasting(DIG, 2), lasting(CUT, 1), lasting(POT, 2))
ROOTS = StoreId("roots")
LEAKS = small(rate("lost", On.STORE, "roots", -2), cards=LINES)
"""The pot's bar takes four roots in its two hours, and two more an hour are lost: four are gone in one hour, at half of the bar."""
FED = small(rate("came", On.STORE, "roots", 1), cards=LINES)
POTS = QueuedRun(CardId("pot"))
FEW_MEALS = OnStore(StoreId("meals"), False, AmountMark(0), AmountMark(units(20)))
COOK, CHOP = TapRule(FEW_MEALS, CardId("pot")), TapRule(FEW_MEALS, CardId("cut"))
HALF = HOUR * 1000


def ruled(*rules: Rule, made: Catalogue = LEAKS, queue: tuple[Queued, ...] = (), roots: int = 4) -> Played:
    loop = town(made, mix("dig", dig=10_000), days={PLAYER: Day(mix("dig").id, rules)}, facts=OPEN, roots=roots)
    return replace_queue(loop, *queue)


def filled(loop: Played, roots: int) -> Played:
    loop.economy = replace(loop.economy, stores={**loop.economy.stores, ROOTS: put(units(roots), loop.economy.time)})
    return loop


def test_the_hands_go_to_the_mix_when_the_line_runs_dry_in_the_middle_of_its_bar() -> None:
    loop = through(ruled(COOK), HOUR - 1)
    assert on(loop) == {PLAYER: {"pot": 1}}
    through(loop, 4 * HOUR)
    assert (there(loop.economy, "meals"), there(loop.economy, "stone")) == (1, 3) and on(loop) == {PLAYER: {"dig": 1}}
    assert loop.economy.days[PLAYER].bars == {"pot": HALF} and loop.economy.days[PLAYER].tap is None


def test_the_hands_go_to_the_next_rule_that_can() -> None:
    loop = through(ruled(COOK, CHOP), 3 * HOUR)
    assert (there(loop.economy, "meals"), there(loop.economy, "wood")) == (1, 2) and "stone" not in loop.economy.stores


def test_the_line_goes_on_from_its_count_once_the_store_has_what_the_rest_takes() -> None:
    loop = through(ruled(COOK, CHOP), 3 * HOUR)
    assert on(through(filled(loop, 1), 3 * HOUR + 1)) == {PLAYER: {"cut": 1}}, "the rest of the bar takes two"
    through(loop, 4 * HOUR - 1)
    assert on(through(filled(loop, 50), 5 * HOUR - 1)) == {PLAYER: {"pot": 1}}
    assert loop.economy.days[PLAYER].bars[CardId("pot")] == HALF + (HOUR - 1) * 1000
    assert there(through(loop, 5 * HOUR).economy, "meals") == 2


def test_a_rule_begins_a_line_at_the_instant_the_store_has_a_whole_bar_of_it() -> None:
    loop = ruled(COOK, made=FED, roots=0)
    assert on(through(loop, 4 * HOUR - 1)) == {PLAYER: {"dig": 1}} and on(through(loop, 4 * HOUR)) == {PLAYER: {"pot": 1}}
    whole = through(ruled(COOK, made=FED, roots=0), 5 * HOUR).economy
    assert (there(whole, "stone"), there(whole, "meals")) == (4, 1), "and with nobody looking at that instant"


@pytest.mark.parametrize("queued", [False, True])
def test_a_line_that_has_begun_with_just_what_it_takes_stops_nothing_on_the_way(queued: bool) -> None:
    """What its rest takes falls with the store. Read as the moment it can begin, that would stop the town at every second of its bar."""
    made, stops = small(cards=LINES), list[int]()
    loop = ruled(made=made, queue=(POTS,)) if queued else ruled(COOK, made=made)
    loop.run(2 * HOUR - 1, seen=lambda at: stops.append(at.town.economy.time))
    assert on(loop) == {PLAYER: {"pot": 1}}
    assert len(stops) < 10


def test_a_queued_run_counts_what_a_rule_has_done_of_the_bar() -> None:
    loop = through(ruled(COOK), 2 * HOUR)
    loop.economy = replace(loop.economy, days={PLAYER: replace(loop.economy.days[PLAYER], rules=(), on=())})
    replace_queue(filled(loop, 50), POTS)
    assert on(through(loop, 3 * HOUR - 1)) == {PLAYER: {"pot": 1}} and loop.economy.days[PLAYER].bars == {}
    assert loop.economy.orders.queue == (replace(POTS, done=HALF + (HOUR - 1) * 1000),)
    assert through(loop, 3 * HOUR).economy.orders.queue == () and there(loop.economy, "meals") == 2


def test_a_queued_run_begins_with_what_the_rest_of_a_rules_bar_takes() -> None:
    """Two roots, where a whole bar takes four. The other entry would overtake a stuck one."""
    loop = through(ruled(COOK), 2 * HOUR)
    loop.economy = replace(loop.economy, days={PLAYER: replace(loop.economy.days[PLAYER], rules=(), on=())})
    assert on(through(replace_queue(filled(loop, 2), POTS, QueuedRun(CardId("cut"))), 2 * HOUR + 1)) == {PLAYER: {"pot": 1}}


@pytest.mark.parametrize("made", [LEAKS, FED])
@pytest.mark.parametrize("queue", [(), (POTS,)])
@pytest.mark.parametrize("cut", [1, HOUR - 1, HOUR, HOUR + 1, 4 * HOUR, 7 * HOUR + 7])
def test_cut_anywhere_the_save_is_the_same(made: Catalogue, queue: tuple[Queued, ...], cut: int) -> None:
    whole, parts = (through(ruled(COOK, CHOP, made=made, queue=queue), at) for at in (12 * HOUR, cut))
    through(parts, 12 * HOUR)
    assert whole.now().town.economy == parts.now().town.economy
