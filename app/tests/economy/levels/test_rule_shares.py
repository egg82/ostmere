"""A rule on a store by shares of what it has room for (SC75): the two amounts follow the cap, with nobody looking too."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Fact, Op
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.design.ids import PLAYER
from ashfall_app.design.parts.kept import Holder
from ashfall_app.economy.state import AmountMark, Day, MixRule, OnStore, QueuedMix, ShareMark, StoreShare, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE, units
from tests.economy.hands.test_hands import CUT, DIG, mix, on, town
from tests.economy.small import HOUR, OPEN, Played, line, rate, small, there, through

WOOD = StoreId("wood")
LARGER = Atom(Fact.SEEN, "larger", Op.TRUE)
MADE = small(rate("room", On.CAP, "wood", 40, Per.STANDING, Do.SET), rate("more", On.CAP, "wood", 80, Per.STANDING, Do.SET, LARGER),
             rate("burns", On.STORE, "wood", -2), cards=(DIG, replace(CUT, standing=line("cut", {"wood": 4}).standing)))
"""Wood goes up by two an hour while it is cut, and down by two while it isn't."""
QUARTER = OnStore(WOOD, False, ShareMark(2500), ShareMark(7500))


def ruled(when: OnStore, wood: int, made: Catalogue = MADE) -> Played:
    return town(made, mix("dig", dig=10_000), mix("cut", cut=10_000), days={PLAYER: Day(mix("dig").id, (MixRule(when, mix("cut").id),))},
                facts=OPEN, wood=wood)


def larger(loop: Played) -> Played:
    loop.given = {**loop.given, (Fact.SEEN, "larger"): True}
    loop.put()
    return loop


def turned(loop: Played, hours: int) -> list[tuple[bool, int]]:
    """Whether the rule is on, and what the store held as that began, over so many hours that nobody stops in."""
    out = list[tuple[bool, int]]()

    def look(at: object) -> None:
        now = bool(loop.economy.days[PLAYER].on)
        if not out or out[-1][0] != now:
            out.append((now, round(there(loop.economy, "wood"))))

    assert loop.run(loop.economy.time + hours * HOUR, seen=look) is None
    return out


def test_it_turns_at_its_shares_of_the_cap() -> None:
    assert turned(ruled(QUARTER, 20), 30) == [(False, 20), (True, 10), (False, 30), (True, 10)]


def test_a_cap_that_doubles_moves_both_levels_with_it() -> None:
    loop = through(ruled(QUARTER, 30), 2 * HOUR)
    assert turned(larger(loop), 60) == [(False, 26), (True, 20), (False, 60), (True, 20)]


def test_a_rule_that_is_on_goes_on_to_the_new_amount() -> None:
    loop = through(ruled(QUARTER, 12), 5 * HOUR)
    assert loop.economy.days[PLAYER].on == (0,)
    assert turned(larger(loop), 40) == [(True, 18), (False, 60)]


def test_a_larger_cap_alone_sets_a_rule_off() -> None:
    loop = through(ruled(QUARTER, 18), HOUR)
    assert on(loop) == {PLAYER: {"dig": 1}} and on(larger(loop)) == {PLAYER: {"cut": 1}}


def test_an_amount_stays_where_it_is() -> None:
    loop = through(ruled(OnStore(WOOD, False, AmountMark(units(10)), AmountMark(units(30))), 30), 2 * HOUR)
    assert turned(larger(loop), 20) == [(False, 26), (True, 10), (False, 30)]


@pytest.mark.parametrize("taps", [False, True])
def test_one_at_the_whole_comes_on_as_the_store_is_full(taps: bool) -> None:
    when = OnStore(WOOD, True, ShareMark(10_000), ShareMark(5000))
    rule = TapRule(when, CardId("dig")) if taps else MixRule(when, mix("dig").id)
    loop = town(MADE, mix("dig", dig=10_000), mix("cut", cut=10_000), days={PLAYER: Day(mix("cut").id, (rule,))}, facts=OPEN, wood=38)
    assert turned(loop, 13) == [(False, 38), (True, 40), (False, 20)]


@pytest.mark.parametrize("and_when", [None, OnStore(StoreId("stone"), False, AmountMark(units(9)), AmountMark(units(31))), OnStore(WOOD, True, ShareMark(1000), ShareMark(500))])
def test_a_look_on_the_way_changes_nothing(and_when: OnStore | None) -> None:
    def fresh() -> Played:
        loop = ruled(QUARTER, 23)
        [rule] = loop.economy.days[PLAYER].rules
        loop.economy = replace(loop.economy, days={PLAYER: replace(loop.economy.days[PLAYER], rules=(replace(rule, and_when=and_when),))})
        return loop

    whole = through(fresh(), 70 * HOUR).economy
    loop = fresh()
    for stop in range(7919, 70 * HOUR, 7919):
        through(loop, stop)
    assert through(loop, 70 * HOUR).economy == whole


CELLAR = replace(rate("cellar", On.CAP, "meat", 48, Per.STANDING, Do.SET), held_in=Holder.CELLAR)


@pytest.mark.parametrize(("meat", "strips", "moves", "over"), [
    (50, 50, {"smoked_strips": 3}, True),
    (45, 40, {"smoked_strips": 5, "meat": 1}, True),
    (45, 80, {"smoked_strips": -4}, False),
    (40, 78, {"smoked_strips": -5, "meat": 1}, False),
    (55, 60, {"smoked_strips": 2, "meat": -3}, False),
])
def test_a_cap_that_moves_with_the_other_store_of_the_cellar_is_followed(meat: int, strips: int, moves: Mapping[str, int], over: bool) -> None:
    """Meat's cap is 84 less the strips over 36. The rule turns in the very second that it would with a look at each one."""
    when = OnStore(StoreId("meat"), over, ShareMark(7500), ShareMark(7500))
    made = small(CELLAR, *(rate(f"r_{s}", On.STORE, s, n) for s, n in moves.items()), cards=(DIG, CUT))

    def fresh() -> Played:
        return town(made, mix("dig", dig=10_000), mix("cut", cut=10_000), days={PLAYER: Day(mix("dig").id, (MixRule(when, mix("cut").id),))},
                    facts=OPEN, meat=meat, smoked_strips=strips)

    def share(loop: Played) -> bool:
        cap = 84 * QUANTITY_SCALE - max(0, loop.now().town.economy.stores[StoreId("smoked_strips")].start_value - 36 * QUANTITY_SCALE)
        held = loop.economy.stores[StoreId("meat")].start_value
        return held > cap * 3 // 4 if over else held < cap * 3 // 4

    loop, turns = fresh(), list[int]()

    def look(at: object) -> None:
        if loop.economy.days[PLAYER].on and not turns:
            turns.append(loop.economy.time)

    loop.run(12 * HOUR, seen=look)
    [at] = turns
    assert at > 0 and not share(through(fresh(), at - 1)) and share(through(fresh(), at))


@pytest.mark.parametrize(("meat", "strips", "moves"), [
    (50, 50, {"smoked_strips": 3}),
    (45, 40, {"smoked_strips": 5, "meat": 1}),
    (40, 60, {"smoked_strips": 5, "meat": -1}),
    (20, 70, {"smoked_strips": -4, "meat": 5}),
])
def test_a_queued_share_of_a_moving_cap_is_done_in_its_second(meat: int, strips: int, moves: Mapping[str, int]) -> None:
    made = small(CELLAR, *(rate(f"r_{s}", On.STORE, s, n) for s, n in moves.items()), cards=(DIG, CUT))

    def fresh() -> Played:
        loop = town(made, mix("dig", dig=10_000), mix("cut", cut=10_000), days={PLAYER: Day(mix("dig").id)}, facts=OPEN,
                    meat=meat, smoked_strips=strips)
        queue = (QueuedMix(mix("cut").id, StoreShare(StoreId("meat"), 7500)),)
        loop.economy = replace(loop.economy, orders=replace(loop.economy.orders, queue=queue))
        return loop

    def share(loop: Played) -> bool:
        cap = 84 * QUANTITY_SCALE - max(0, loop.now().town.economy.stores[StoreId("smoked_strips")].start_value - 36 * QUANTITY_SCALE)
        return loop.economy.stores[StoreId("meat")].start_value >= -(-(cap // QUANTITY_SCALE) * 3 // 4) * QUANTITY_SCALE

    loop, done = fresh(), list[int]()

    def look(at: object) -> None:
        if not loop.economy.orders.queue and not done:
            done.append(loop.economy.time)

    loop.run(12 * HOUR, seen=look)
    [at] = done
    assert at > 0 and not share(through(fresh(), at - 1)) and share(through(fresh(), at))
