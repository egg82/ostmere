"""In the opening a share of the mix starts a card with no count again and again, as main's does (ruling 454)."""
from dataclasses import replace

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.cards import send
from ashfall_app.economy.state import AmountMark, Day, OnStore, Queued, Rule, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.hands.test_hands import CUT, DIG, mix, on, town
from tests.economy.hands.queue.test_hands_queue import RACK, REST, run
from tests.economy.small import HOUR, OPEN, Played, small, there, through
from tests.economy.towns import units

THRICE = replace(REST, id=CardId("thrice"), stages=3)
LATER = replace(REST, id=CardId("later"), stretch=DIG.stretch)
MADE = small(cards=(DIG, CUT, REST, RACK, THRICE, LATER))
SHARED = CardId("rest")


def halved(card: str = "rest", rules: tuple[Rule, ...] = (), queue: tuple[Queued, ...] = ()) -> Played:
    loop = town(MADE, mix("both", dig=5_000, **{card: 5_000}), days={PLAYER: Day(mix("both").id, rules)}, wood=2, facts=OPEN)
    loop.economy = replace(loop.economy, orders=replace(loop.economy.orders, queue=queue))
    return loop


def stage(loop: Played, card: str) -> int:
    return loop.economy.cards[CardId(card)].stage if CardId(card) in loop.economy.cards else 0


def test_its_share_works_its_bar_with_no_tap_and_starts_the_next() -> None:
    loop = through(halved(), HOUR)
    assert on(loop)[PLAYER][SHARED] * 2 == 1 and loop.economy.days[PLAYER].tap is None
    through(loop, 9 * HOUR)
    assert (stage(loop, "rest"), there(loop.economy, "stone") * 2) == (2, 9), "a bar of two hours takes four at half of the hands"


@pytest.mark.parametrize("card", ["thrice", "later"])
def test_a_card_with_a_count_and_one_after_the_opening_wait_for_a_tap(card: str) -> None:
    assert stage(through(halved(card), 9 * HOUR), card) == 0


def test_with_no_share_nothing_starts_it() -> None:
    assert stage(through(halved("cut"), 9 * HOUR), "rest") == 0


def test_a_tap_on_it_gives_the_bar_all_the_hands_and_then_the_share_goes_on() -> None:
    loop = through(halved(), HOUR)
    loop.economy = send(loop.economy, SHARED, ())
    through(loop, 2 * HOUR)
    assert on(loop) == {PLAYER: {"rest": 1}} and loop.economy.days[PLAYER].tap == "rest"
    through(loop, 3 * HOUR)
    assert stage(loop, "rest") == 1 and loop.economy.days[PLAYER].tap is None and on(loop)[PLAYER][SHARED] * 2 == 1


def test_the_head_of_the_queue_and_a_rule_take_all_the_hands_for_it_too() -> None:
    rule = TapRule(OnStore(StoreId("wood"), False, AmountMark(units(2)), AmountMark(units(3))), SHARED)
    for loop in (halved(queue=(run("rest"),)), halved(rules=(rule,))):
        assert on(through(loop, HOUR)) == {PLAYER: {"rest": 1}}


def test_a_tap_goes_on_with_what_the_share_has_done_of_the_bar() -> None:
    loop = through(halved(), HOUR)
    loop.economy = send(loop.economy, SHARED, ())
    ends = HOUR + 3 * HOUR // 2
    assert stage(through(loop, ends - 1), "rest") == 0 and stage(through(loop, ends), "rest") == 1, "half an hour of the two is done"


@pytest.mark.parametrize("cut", [1, HOUR, 4 * HOUR - 1, 4 * HOUR, 5 * HOUR + 1])
def test_cut_anywhere_the_save_is_the_same(cut: int) -> None:
    whole, parts = through(halved(queue=(run("rest"),)), 9 * HOUR), through(through(halved(queue=(run("rest"),)), cut), 9 * HOUR)
    assert whole.now().town.economy == parts.now().town.economy
