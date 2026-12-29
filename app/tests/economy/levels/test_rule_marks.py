"""Each mark of a store rule is an amount or a share, chosen for itself (RL1): an amount stays as the store grows, a share grows with it."""
from dataclasses import replace

import pytest

from ashfall_app.design.effects import Do, On, Per
from ashfall_app.design.conditions import Fact
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.hands.mixes import rule_holds
from ashfall_app.economy.limits.asked import rule_fits
from ashfall_app.economy.state import AmountMark, Day, MixRule, OnStore, ShareMark, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from tests.economy.hands.test_hands import mix, town
from tests.economy.levels.test_rule_shares import CELLAR, CUT, DIG, LARGER, MADE, WOOD, larger, ruled, turned
from tests.economy.small import HOUR, OPEN, Played, line, rate, small, through


def amount(n: int) -> AmountMark:
    return AmountMark(units(n))


def under(at: AmountMark | ShareMark, until: AmountMark | ShareMark) -> OnStore:
    return OnStore(WOOD, False, at, until)


def test_an_amount_stays_and_a_share_grows_as_the_store_does() -> None:
    """Room is 40, then 80: under 10, until three quarters, is 10 until 30 and then 10 until 60."""
    when = under(amount(10), ShareMark(7500))
    loop = through(ruled(when, 30), 2 * HOUR)
    assert turned(larger(loop), 70) == [(False, 26), (True, 10), (False, 60), (True, 10)]


def test_a_share_grows_and_an_amount_stays_in_the_other_order() -> None:
    """Under a quarter, until 30: 10 until 30, then 20 until 30."""
    when = under(ShareMark(2500), amount(30))
    loop = through(ruled(when, 30), 2 * HOUR)
    assert turned(larger(loop), 30)[:4] == [(False, 26), (True, 20), (False, 30), (True, 20)]


@pytest.mark.parametrize("taps", [False, True])
def test_an_amount_past_the_room_counts_as_full_for_as_long_as_it_is(taps: bool) -> None:
    """Over 60 with room for 40 comes on as the store is full; with room for 80 it waits for 60."""
    when = OnStore(WOOD, True, amount(60), amount(20))
    rule = TapRule(when, CardId("dig")) if taps else MixRule(when, mix("dig").id)

    def fresh() -> Played:
        return town(MADE, mix("dig", dig=10_000), mix("cut", cut=10_000), days={PLAYER: Day(mix("cut").id, (rule,))}, facts=OPEN, wood=38)

    assert turned(fresh(), 13) == [(False, 38), (True, 40), (False, 20)]
    assert turned(larger(fresh()), 30)[:2] == [(False, 38), (True, 60)]


def test_a_rule_under_an_amount_past_the_room_lets_go_as_the_store_is_full() -> None:
    assert turned(ruled(under(amount(10), amount(60)), 8), 20) == [(True, 8), (False, 40)]


def stops(loop: Played, hours: int) -> tuple[int, int]:
    """How often the loop stops over those hours, and how often the rule turns."""
    seen = list[bool]()
    assert loop.run(loop.economy.time + hours * HOUR, seen=lambda _: seen.append(bool(loop.economy.days[PLAYER].on))) is None
    return len(seen), sum(a != b for a, b in zip(seen, seen[1:]))


@pytest.mark.parametrize("when", [
    under(amount(30), ShareMark(2500)),
    under(ShareMark(7500), amount(5)),
    OnStore(WOOD, True, ShareMark(2500), amount(30)),
    OnStore(WOOD, True, amount(12), ShareMark(9000)),
])
def test_a_mark_on_the_wrong_side_lets_go_a_thing_from_where_it_comes_on(when: OnStore) -> None:
    """Room is 40, so `until` is on the wrong side of `at`. The mix turns the store back each time: two an hour, so a thing takes half one."""
    made = ruled(when, 20) if not when.over else town(MADE, mix("dig", dig=10_000), mix("cut", cut=10_000),
                                                      days={PLAYER: Day(mix("cut").id, (MixRule(when, mix("dig").id),))}, facts=OPEN, wood=20)
    through(made, 20 * HOUR)
    mark = when.at.units if isinstance(when.at, AmountMark) else units(when.at.share_bp * 40 // 10_000)
    held = list[int]()
    made.run(made.economy.time + 10 * HOUR, seen=lambda _: held.append(made.economy.stores[WOOD].start_value))
    assert min(held) >= mark - units(1) - 1 and max(held) <= mark + units(1) + 1
    count, turns = stops(made, 10)
    assert 5 <= turns <= 21 and count < 100


@pytest.mark.parametrize("when", [
    under(ShareMark(5000), ShareMark(5000)),
    under(amount(20), amount(20)),
    under(amount(20), AmountMark(units(20) + 1)),
])
def test_marks_nearer_than_a_thing_let_go_a_whole_thing_past_where_they_come_on(when: OnStore) -> None:
    """The mix turns the store back each time, two an hour: with no thing between the marks it would turn every second."""
    loop = through(ruled(when, 16), 4 * HOUR)
    count, turns = stops(loop, 4)
    assert count < 40 and 2 <= turns <= 9


@pytest.mark.parametrize(("when", "expect"), [
    (under(amount(10), amount(11)), [(True, 8), (False, 11), (True, 10), (False, 11)]),
    (under(amount(10), amount(14)), [(True, 8), (False, 14), (True, 10), (False, 14)]),
])
def test_marks_a_thing_apart_or_more_mean_what_they_did(when: OnStore, expect: list[tuple[bool, int]]) -> None:
    assert turned(ruled(when, 8), 12)[:4] == expect


def test_a_line_that_stops_short_of_the_store_is_not_searched_for_past_there() -> None:
    """Over 45, until three fifths: the cap rises, and the line it lets go at rises with it and stops a thing under 45."""
    when = OnStore(StoreId("meat"), True, amount(45), ShareMark(6000))
    made = small(CELLAR, rate("r", On.STORE, "smoked_strips", -4), cards=(DIG, CUT))
    loop = town(made, mix("dig", dig=10_000), mix("cut", cut=10_000), days={PLAYER: Day(mix("dig").id, (MixRule(when, mix("cut").id),))},
                facts=OPEN, meat=50, smoked_strips=60)
    count, turns = stops(loop, 8)
    assert loop.economy.days[PLAYER].on == (0,) and count < 40 and turns == 0


@pytest.mark.parametrize("taps", [False, True])
def test_a_room_that_shrinks_past_the_mark_lets_a_latched_rule_go(taps: bool) -> None:
    """Under 10 until three quarters is on. The room falls to 12, and three quarters of it is 9: the rule lets go at 11."""
    when = under(amount(10), ShareMark(7500))
    rule = TapRule(when, CardId("cut")) if taps else MixRule(when, mix("cut").id)
    shrinks = small(rate("room", On.CAP, "wood", 12, Per.STANDING, Do.SET), rate("more", On.CAP, "wood", 40, Per.STANDING, Do.SET, LARGER),
                    rate("burns", On.STORE, "wood", -2), cards=(DIG, replace(CUT, standing=line("cut", {"wood": 4}).standing)))
    loop = town(shrinks, mix("dig", dig=10_000), mix("cut", cut=10_000), days={PLAYER: Day(mix("dig").id, (rule,))},
                facts=OPEN, wood=8)
    through(larger(loop), HOUR // 4)
    assert loop.economy.days[PLAYER].on == (0,)
    loop.given = {**loop.given, (Fact.SEEN, "larger"): False}
    loop.put()
    count, turns = stops(loop, 10)
    assert count < 100 and 1 <= turns <= 21


@pytest.mark.parametrize(("at", "until", "fits"), [
    (amount(10), amount(30), True), (amount(30), amount(10), False), (ShareMark(2500), ShareMark(7500), True),
    (ShareMark(7500), ShareMark(2500), False), (amount(30), ShareMark(1), True), (ShareMark(10_000), amount(0), True),
    (ShareMark(10_001), amount(5), False), (amount(5), ShareMark(-1), False), (amount(-1), ShareMark(5), False),
])
def test_two_marks_are_compared_only_in_one_unit(at: AmountMark | ShareMark, until: AmountMark | ShareMark, fits: bool) -> None:
    loop = ruled(under(amount(10), amount(30)), 20, replace(MADE, stores=frozenset({WOOD})))
    assert rule_fits(loop.now().town, MixRule(under(at, until), mix("cut").id)) is fits


@pytest.mark.parametrize(("meat", "strips", "moves", "when"), [
    (50, 50, {"smoked_strips": 3}, OnStore(StoreId("meat"), True, ShareMark(7500), amount(20))),
    (45, 40, {"smoked_strips": 5, "meat": 1}, OnStore(StoreId("meat"), True, ShareMark(7500), amount(70))),
    (45, 80, {"smoked_strips": -4}, OnStore(StoreId("meat"), False, ShareMark(7500), amount(80))),
    (50, 50, {"smoked_strips": 3}, OnStore(StoreId("meat"), True, amount(75), amount(20))),
    (50, 40, {"smoked_strips": 5}, OnStore(StoreId("meat"), True, amount(70), ShareMark(5000))),
    (45, 40, {"smoked_strips": 5, "meat": 1}, OnStore(StoreId("meat"), True, amount(70), amount(20))),
    (65, 40, {"smoked_strips": 5}, OnStore(StoreId("meat"), True, amount(75), amount(20))),
    (40, 40, {"smoked_strips": 5, "meat": 1}, OnStore(StoreId("meat"), True, amount(90), ShareMark(5000))),
])
@pytest.mark.parametrize("second", [False, True])
def test_marks_of_both_units_are_followed_as_a_cap_moves(meat: int, strips: int, moves: dict[str, int], when: OnStore, second: bool) -> None:
    """Meat's cap is 84 less the strips over 36. The rule turns in the very second that it would with a look at each one, beside
    another thing that it waits on and that holds all along too."""
    made = small(CELLAR, *(rate(f"r_{s}", On.STORE, s, n) for s, n in moves.items()), cards=(DIG, CUT))
    ruling = MixRule(OnStore(StoreId("smoked_strips"), True, amount(1), amount(0)), mix("cut").id, when) if second else MixRule(when, mix("cut").id)

    def fresh() -> Played:
        return town(made, mix("dig", dig=10_000), mix("cut", cut=10_000), days={PLAYER: Day(mix("dig").id, (ruling,))},
                    facts=OPEN, meat=meat, smoked_strips=strips)

    def on_line(loop: Played) -> bool:
        cap = units(84) - max(0, loop.now().town.economy.stores[StoreId("smoked_strips")].start_value - units(36))
        line = when.at.share_bp * cap // 10_000 if isinstance(when.at, ShareMark) else min(when.at.units, cap)
        held = loop.economy.stores[StoreId("meat")].start_value
        return held > min(line, cap - 1) if when.over else held < line

    loop, turns = fresh(), list[int]()

    def look(at: object) -> None:
        if rule_holds(loop.now().town, loop.economy.days[PLAYER], 0) and not turns:
            turns.append(loop.economy.time)

    loop.run(12 * HOUR, seen=look)
    [at] = turns
    assert at > 0 and not on_line(through(fresh(), at - 1)) and on_line(through(fresh(), at))
