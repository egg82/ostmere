"""A store rule always spans a whole thing (RL2): where the store is too full or too empty for it to let go that far past
where it comes on, it comes on that much sooner."""
from fractions import Fraction

import pytest

from ashfall_app.design.effects import Do, On, Per
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.limits.rule_lines import bend_rooms, lines, moving_lines
from ashfall_app.economy.state import AmountMark, Day, MixRule, OnStore, Rule, ShareMark, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE, units
from tests.economy.hands.test_hands import mix, town
from tests.economy.levels.test_rule_shares import CELLAR, CUT, DIG, MADE, WOOD
from tests.economy.small import HOUR, OPEN, Played, rate, small, there, through

type Mark = AmountMark | ShareMark

FULL, ALL, NOUGHT, NONE_OF = AmountMark(units(40)), ShareMark(10_000), AmountMark(0), ShareMark(0)
"""Wood has room for 40."""


def rule_of(when: OnStore, taps: bool) -> tuple[Rule, str]:
    """The rule, and what is done while it is off. Over it, wood is burnt; under it, cut."""
    does, else_does = ("dig", "cut") if when.over else ("cut", "dig")
    return (TapRule(when, CardId(does)) if taps else MixRule(when, mix(does).id)), else_does


def watched(loop: Played, to: int) -> tuple[list[tuple[bool, int]], int, float]:
    """As `turned`, with how often the loop stopped, and what the store holds at `to`."""
    out, stops = list[tuple[bool, int]](), 0

    def look(at: object) -> None:
        nonlocal stops
        stops += 1
        now = bool(loop.economy.days[PLAYER].on)
        if not out or out[-1][0] != now:
            out.append((now, round(there(loop.economy, "wood"))))

    assert loop.run(to, seen=look) is None
    return out, stops, float(there(through(loop, to).economy, "wood"))


@pytest.mark.parametrize("taps", [False, True])
@pytest.mark.parametrize(("at", "until"), [
    (ALL, ALL), (FULL, FULL), (FULL, ALL), (ALL, FULL),
    (ShareMark(9900), ALL), (AmountMark(units(40) - 1), FULL), (ShareMark(9900), FULL),
])
def test_one_that_can_let_go_no_later_than_full_comes_on_a_thing_under_it(at: Mark, until: Mark, taps: bool) -> None:
    rule, else_does = rule_of(OnStore(WOOD, False, at, until), taps)
    loop = town(MADE, mix("dig", dig=10_000), mix("cut", cut=10_000), days={PLAYER: Day(mix(else_does).id, (rule,))}, facts=OPEN, wood=40)
    turns, stops, end = watched(loop, 4 * HOUR + HOUR // 4)
    assert turns[:4] == [(False, 40), (True, 39), (False, 40), (True, 39)]
    assert stops < 40 and 39 <= end <= 40


@pytest.mark.parametrize("taps", [False, True])
@pytest.mark.parametrize(("at", "until"), [
    (NONE_OF, NONE_OF), (NOUGHT, NOUGHT), (NOUGHT, NONE_OF), (NONE_OF, NOUGHT),
    (ShareMark(100), NONE_OF), (AmountMark(1), NOUGHT), (ShareMark(100), NOUGHT),
])
def test_one_that_can_let_go_no_later_than_empty_comes_on_a_thing_over_it(at: Mark, until: Mark, taps: bool) -> None:
    rule, else_does = rule_of(OnStore(WOOD, True, at, until), taps)
    loop = town(MADE, mix("dig", dig=10_000), mix("cut", cut=10_000), days={PLAYER: Day(mix(else_does).id, (rule,))}, facts=OPEN, wood=0)
    turns, stops, end = watched(loop, 4 * HOUR + HOUR // 4)
    assert turns[:4] == [(False, 0), (True, 1), (False, 0), (True, 1)]
    assert stops < 40 and 0 <= end <= 1


MEAT, STRIPS = StoreId("meat"), StoreId("smoked_strips")
def cellared(when: OnStore, taps: bool, meat: int, strips: int, moves: dict[str, int]) -> Played:
    """Meat's cap is 84 less the strips over 36. The rule's own work moves nothing."""
    made = small(CELLAR, *(rate(f"r_{s}", On.STORE, s, n) for s, n in moves.items()), cards=(DIG, CUT))
    rule: Rule = TapRule(when, CardId("cut")) if taps else MixRule(when, mix("cut").id)
    return town(made, mix("dig", dig=10_000), mix("cut", cut=10_000), days={PLAYER: Day(mix("dig").id, (rule,))},
                facts=OPEN, meat=meat, smoked_strips=strips)


def cap_of(loop: Played) -> int:
    return units(84) - max(0, loop.now().town.economy.stores[STRIPS].start_value - units(36))


def under_start(loop: Played, at: Mark, taps: bool) -> int:
    """A rule that taps is on at its mark too."""
    cap = cap_of(loop)
    mine = at.share_bp * cap // 10_000 if isinstance(at, ShareMark) else at.units
    return min(mine, cap - QUANTITY_SCALE) + taps


@pytest.mark.parametrize("taps", [False, True])
@pytest.mark.parametrize(("at", "until"), [(ALL, ALL), (AmountMark(units(90)), AmountMark(units(90))), (ShareMark(9900), AmountMark(units(90)))])
def test_under_a_moving_full_comes_on_a_thing_under_the_cap_of_the_second(at: Mark, until: Mark, taps: bool) -> None:
    """The strips rise by five an hour, and the meat by one: the cap comes down to meet it."""
    def fresh() -> Played:
        return cellared(OnStore(MEAT, False, at, until), taps, 70, 40, {"smoked_strips": 5, "meat": 1})

    def under(loop: Played) -> bool:
        return loop.economy.stores[MEAT].start_value < under_start(loop, at, taps)

    loop = fresh()
    assert under(loop)
    loop.run(1)
    assert loop.economy.days[PLAYER].on
    seen = list[bool]()
    assert loop.run(4 * HOUR, seen=lambda _: seen.append(bool(loop.economy.days[PLAYER].on))) is None
    assert len(seen) < 40 and sum(a != b for a, b in zip(seen, seen[1:])) <= 1
    assert loop.economy.stores[MEAT].start_value <= cap_of(loop)


@pytest.mark.parametrize("taps", [False, True])
@pytest.mark.parametrize(("meat", "moves", "when"), [
    (70, {"smoked_strips": 5}, OnStore(MEAT, True, AmountMark(units(90)), AmountMark(units(20)))),
    (50, {"smoked_strips": 5}, OnStore(MEAT, False, AmountMark(units(60)), AmountMark(units(90)))),
])
def test_a_line_that_rides_a_falling_cap_meets_a_still_store_in_its_second(meat: int, moves: dict[str, int], when: OnStore, taps: bool) -> None:
    """Meat holds still, so only the cap brings the line to it: an amount past the room falls as the cap does."""
    def fresh() -> Played:
        return cellared(when, taps, meat, 40, moves)

    def full(loop: Played) -> bool:
        """Either rule turns as the store is full: the first comes on there, the second lets go there."""
        return loop.economy.stores[MEAT].start_value >= cap_of(loop)

    loop, turns = fresh(), list[int]()
    loop.run(1)
    was = bool(loop.economy.days[PLAYER].on)
    assert was is not when.over

    def look(at: object) -> None:
        if bool(loop.economy.days[PLAYER].on) is not was and not turns:
            turns.append(loop.economy.time)

    loop.run(12 * HOUR, seen=look)
    [at] = turns
    assert not full(through(fresh(), at - 1)) and full(through(fresh(), at))


def test_in_a_store_with_room_for_less_than_a_thing_the_span_is_the_room() -> None:
    half = QUANTITY_SCALE // 2
    made = small(rate("room", On.CAP, "wood", Fraction(1, 2), Per.STANDING, Do.SET), cards=(DIG, CUT))
    at = town(made, mix("dig", dig=10_000), facts=OPEN).now().town
    mine = MixRule(OnStore(WOOD, False, ALL, ALL), mix("dig").id)
    assert lines(at, mine, OnStore(WOOD, False, ALL, ALL)) == (1, half)
    assert lines(at, mine, OnStore(WOOD, True, NONE_OF, NONE_OF)) == (half - 1, 0)


THINGS = (0, 1, units(1) - 1, units(1), units(7), units(30), units(90))
SHARES = (0, 100, 2500, 7500, 9900, 10_000)
MARKS: tuple[Mark, ...] = (*(AmountMark(n) for n in THINGS), *(ShareMark(bp) for bp in SHARES))


def bends(over: bool, at: Mark, until: Mark) -> list[tuple[int, int]]:
    """The rooms, an eighth of a thing apart, between which a line of the rule begins to move another way."""
    when = OnStore(WOOD, over, at, until)
    rule = MixRule(when, mix("dig").id)

    def speeds(room: int) -> tuple[Fraction, Fraction]:
        on, off = moving_lines(rule, when, room, Fraction(-1))
        return on[1], off[1]

    rooms = range(QUANTITY_SCALE // 8, units(100), QUANTITY_SCALE // 8)
    seen = [speeds(room) for room in rooms]
    return [(a, b) for a, b, was, now in zip(rooms, rooms[1:], seen, seen[1:]) if was != now]


@pytest.mark.parametrize("over", [False, True])
def test_every_room_at_which_a_line_bends_is_one_the_loop_stops_at(over: bool) -> None:
    missed = [(at, until, a, b) for at in MARKS for until in MARKS for a, b in bends(over, at, until)
              if not any(a - 4 <= kink <= b + 4 for kink in bend_rooms(OnStore(WOOD, over, at, until)))]
    assert not missed, f"{len(missed)}, the first {missed[:3]}"


@pytest.mark.parametrize("taps", [False, True])
def test_a_line_a_thing_under_a_rising_cap_leaves_a_still_store_in_its_second(taps: bool) -> None:
    """Over 90, past the room, on since the store was full. It lets go a thing under the cap, which rises as the strips are eaten."""
    def fresh() -> Played:
        return cellared(OnStore(MEAT, True, AmountMark(units(90)), AmountMark(units(90))), taps, 70, 50, {"smoked_strips": -4})

    def under(loop: Played) -> bool:
        return loop.economy.stores[MEAT].start_value <= cap_of(loop) - QUANTITY_SCALE

    loop, turns = fresh(), list[int]()
    loop.run(1)
    assert loop.economy.days[PLAYER].on

    def look(at: object) -> None:
        if not loop.economy.days[PLAYER].on and not turns:
            turns.append(loop.economy.time)

    loop.run(2 * HOUR, seen=look)
    [at] = turns
    assert not under(through(fresh(), at - 1)) and under(through(fresh(), at))
