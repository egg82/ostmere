"""The latches of a rule that waits on two things: each stays with its rule and its half, and half a rule is no rule."""
from dataclasses import replace

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.hands.days import only
from ashfall_app.economy.needs.rules_over import stores_on
from ashfall_app.economy.hands.mixes import delete_mix, rule_holds
from ashfall_app.economy.orders import RulesSet, ordered
from ashfall_app.economy.state import AmountMark, Day, MixRule, OnStore, Otherwise, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.hands.test_hands import CUT, DIG, mix, town
from tests.economy.small import OPEN, Played, small

FIRST, SECOND, OTHER = (OnStore(StoreId(s), False, AmountMark(5), AmountMark(9)) for s in ("wood", "stone", "ash"))
A, B = mix("a", dig=10_000), mix("b", cut=10_000)


def begun(day: Day) -> Played:
    return town(small(cards=(DIG, CUT), stores=("wood", "stone", "ash")), A, B, days={PLAYER: day}, facts=OPEN)


@pytest.mark.parametrize(("on", "and_on", "holds"), [((), (), False), ((0,), (), False), ((), (0,), False), ((0,), (0,), True)])
def test_it_holds_by_both(on: tuple[int, ...], and_on: tuple[int, ...], holds: bool) -> None:
    day = Day(None, (TapRule(FIRST, CardId("dig"), SECOND),), on, and_on=and_on)
    assert rule_holds(begun(day).now().town, day, 0) is stores_on(day, 0) is holds


def test_the_latches_go_with_their_rules_as_others_leave() -> None:
    day = Day(None, (MixRule(FIRST, A.id), MixRule(FIRST, B.id, SECOND), MixRule(Otherwise(), A.id), MixRule(FIRST, B.id, OTHER)), (0, 1), made=(3,), and_on=(1, 3))
    economy = begun(day).economy
    left = delete_mix(economy, A.id).days[PLAYER]
    assert (left.on, left.and_on, left.made) == ((0,), (0, 1), (1,)) and left.rules == (day.rules[1], day.rules[3])
    assert only(day, range(2)) == replace(day, rules=day.rules[:2], and_on=(1,), made=())


@pytest.mark.parametrize(("sent", "on", "and_on"), [
    (MixRule(FIRST, A.id, SECOND), (0,), (0,)), (MixRule(FIRST, A.id), (0,), ()), (MixRule(FIRST, A.id, OTHER), (0,), ()),
    (MixRule(OTHER, A.id, SECOND), (), (0,)), (MixRule(FIRST, B.id, SECOND), (), ())])
def test_each_stays_latched_as_the_player_sets_the_other(sent: MixRule, on: tuple[int, ...], and_on: tuple[int, ...]) -> None:
    town_ = begun(Day(None, (MixRule(FIRST, A.id, SECOND),), (0,), and_on=(0,))).now().town
    town_ = replace(town_, economy=replace(town_.economy, days={PLAYER: Day(None, (MixRule(FIRST, A.id, SECOND),), (0,), and_on=(0,))}))
    day = ordered(town_, RulesSet(PLAYER, (sent,))).days[PLAYER]
    assert (day.on, day.and_on) == (on, and_on)
