"""A line that takes something and could only waste it, as every store it makes is full, gives up the hands. It goes on from its count once there
is room for a whole thing."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import Do, Effect, On, Per
from ashfall_app.design.ids import PLAYER, StateId
from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.economy.cards import send
from ashfall_app.economy.state import AmountMark, Day, NeedIs, OnStore, Queued, QueuedRun, Rule, TapRule
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.hands.test_hands import DIG, mix, on, town
from tests.economy.hands.queue.test_queue_runs import lasting, replace_queue
from tests.economy.levels.test_levels import leveled
from tests.economy.small import HOUR, OPEN, Number, Played, card, line, rate, small, there, through
from tests.economy.towns import units

WEAVE, WATTLE = CardId("weave"), StoreId("wattle")
WOVEN = QueuedRun(WEAVE)
HOURS = 12


def room(store: str, holds: int) -> Effect:
    return rate(f"room_{store}", On.CAP, store, holds, Per.STANDING, Do.SET)


def lost(store: str, an_hour: Number) -> Effect:
    return rate(f"lost_{store}", On.STORE, store, -Fraction(an_hour))


def weaving(*effects: Effect, takes: Mapping[str, Number] | None = None, makes: Mapping[str, Number] | None = None) -> Catalogue:
    """Four an hour, in bars of an hour, from one of the wood each."""
    woven = line("weave", makes or {"wattle": 4}, {"wood": 1} if takes is None else takes)
    return small(room("wattle", 10), room("wood", 1000), room("stone", 1000), room("cord", 6), room("warmth", 6), *effects,
                 cards=(lasting(DIG, 1), lasting(woven, 1), lasting(line("saw", {"planks": 1}), 1)))


ALWAYS_FEW = OnStore(StoreId("wood"), False, AmountMark(units(1000)), AmountMark(units(1000)))
"""Nothing makes wood, so the rule never lets go."""
FILL, SAW = TapRule(ALWAYS_FEW, WEAVE), TapRule(ALWAYS_FEW, CardId("saw"))


def ruled(made: Catalogue, *rules: Rule, wattle: int = units(5), queue: tuple[Queued, ...] = (), **stores: int) -> Played:
    loop = town(made, mix("dig", dig=10_000), days={PLAYER: Day(mix("dig").id, rules)}, facts=OPEN, wood=900)
    loop.economy = replace(loop.economy, stores={**loop.economy.stores, WATTLE: put(wattle, 0), **{StoreId(s): put(units(n), 0) for s, n in stores.items()}})
    return replace_queue(loop, *queue)


@pytest.mark.parametrize("short", [1, 7, 1000, 3_333_333, units(1), units(2) + 1, units(3), units(5) - 7, units(6), units(9) + 1])
def test_the_mix_has_the_hands_again_once_the_store_is_full_in_the_middle_of_a_bar(short: int) -> None:
    loop = ruled(weaving(), FILL, wattle=units(10) - short)
    filled = -(-short * HOUR // units(4)) if short >= units(1) else 0
    assert on(through(loop, filled + 1)) == {PLAYER: {"dig": 1}} and loop.economy.days[PLAYER].tap is None
    assert on(through(loop, HOURS * HOUR)) == {PLAYER: {"dig": 1}}
    assert 9 < there(loop.economy, "wattle") <= 10, "no bar begins without room for a whole thing"


def test_the_next_rule_has_the_hands_and_the_count_is_kept() -> None:
    loop = through(ruled(weaving(), FILL, SAW), 5 * HOUR)
    assert loop.economy.days[PLAYER].bars[WEAVE] == HOUR * 1000 // 4, "a quarter of the second bar, in thousandths"
    assert (there(loop.economy, "planks"), there(loop.economy, "wood")) == (Fraction(15, 4), 895)
    assert "stone" not in loop.economy.stores


def test_it_goes_on_from_its_count_once_there_is_room_for_a_whole_thing() -> None:
    loop = through(ruled(weaving(), FILL), 2 * HOUR)
    for left, runs in ((units(9) + 1, "dig"), (units(9), "weave")):
        loop.economy = replace(loop.economy, stores={**loop.economy.stores, WATTLE: put(left, loop.economy.time)})
        assert on(through(loop, loop.economy.time + 1)) == {PLAYER: {runs: 1}}
    assert loop.economy.days[PLAYER].bars[WEAVE] == (HOUR // 4 + 1) * 1000


@pytest.mark.parametrize("an_hour", [Fraction(1, 2), 1, 3])
def test_a_store_that_is_drawn_on_slowly_turns_the_hands_once_a_thing(an_hour: int | Fraction) -> None:
    """Not at the first drop: that would turn them each second."""
    loop, stops, turns = ruled(weaving(lost("wattle", an_hour)), FILL), list[int](), list[object]()

    def seen(at: object) -> None:
        stops.append(loop.economy.time)
        turns.append(loop.economy.days[PLAYER].tap)
    while loop.run(HOURS * HOUR, seen=seen) is not None:
        pass
    came_on = sum(now is not None and was is None for was, now in zip(turns, turns[1:], strict=False))
    assert 3 <= came_on <= HOURS * an_hour + 1 and len(stops) < 20 * HOURS
    assert there(loop.economy, "stone") > 0 and 8 < there(loop.economy, "wattle") <= 10


@pytest.mark.parametrize(("wattle", "cord"), [(4, 2), (2, 4)])
def test_a_line_that_makes_two_stores_goes_on_until_both_are_full(wattle: int, cord: int) -> None:
    """Whichever of the two it is named for."""
    for makes in ({"wattle": wattle, "cord": cord}, {"cord": cord, "wattle": wattle}):
        loop = ruled(weaving(makes=makes), FILL, wattle=0)
        until = max(Fraction(10, wattle), Fraction(6, cord)) * HOUR
        assert on(through(loop, int(until) - 1)) == {PLAYER: {"weave": 1}}, "one is full, and what comes of it is lost"
        assert on(through(loop, int(until) + 1)) == {PLAYER: {"dig": 1}}
        assert (there(loop.economy, "wattle"), there(loop.economy, "cord")) == (10, 6)


def test_a_line_that_takes_nothing_goes_on_into_a_full_store() -> None:
    assert on(through(ruled(weaving(takes={}), FILL), HOURS * HOUR)) == {PLAYER: {"weave": 1}}


def test_a_line_whose_full_store_a_build_still_wants_goes_on() -> None:
    made = weaving()
    wall = replace(card("wall", {"wattle": 60}), when=made.cards[WEAVE].when)
    made = replace(made, cards={**made.cards, wall.id: wall})
    loop = ruled(made, FILL, wattle=units(60) - units(1) // 2)
    loop.economy = send(loop.economy, wall.id, ())
    assert loop.now().wants and on(through(loop, 1)) == {PLAYER: {"weave": 1}}, "half a thing short of what the wall starts with"
    assert not through(loop, HOUR).now().wants, "it got the rest and started"


COLD = {"cold": Level(Measures.NEED, "warmth", True, Fraction(2), Fraction(5))}


def warmed(*effects: Effect) -> Catalogue:
    """An hour of it warms by two."""
    return leveled(weaving(*effects, makes={"wattle": 4, "warmth": 2}), COLD)


def test_a_line_that_meets_a_need_goes_on_with_its_store_full_until_the_need_is_met() -> None:
    """The rule is on that need. It lets go past five, and the bar goes on to the full of six."""
    loop = ruled(warmed(), TapRule(NeedIs(StateId("cold")), WEAVE), wattle=units(10), warmth=1)
    assert on(through(loop, 5 * HOUR // 2 - 1)) == {PLAYER: {"weave": 1}}
    assert on(through(loop, 5 * HOUR // 2 + 1)) == {PLAYER: {"dig": 1}} and there(loop.economy, "warmth") == 6
    assert on(through(loop, HOURS * HOUR)) == {PLAYER: {"dig": 1}} and there(loop.economy, "stone") == Fraction(19, 2)


def test_a_rule_that_goes_by_a_need_has_its_line_begin_as_there_is_room_again() -> None:
    """A thing an hour is gone from the full store, and nothing else happens at that instant."""
    cold = leveled(weaving(lost("wattle", 1)), COLD)
    loop = through(ruled(cold, TapRule(NeedIs(StateId("cold")), WEAVE), wattle=units(10), warmth=1), 5 * HOUR)
    assert there(loop.economy, "stone") == 4, "a quarter of each hour and a bit is the line's, one hour of the five in all"


@pytest.mark.parametrize("wattle", [5, 10])
def test_a_run_in_the_queue_waits_there_and_holds_nobody_back(wattle: int) -> None:
    saw = QueuedRun(CardId("saw"))
    loop = through(ruled(weaving(), queue=(WOVEN, WOVEN, saw), wattle=units(wattle)), 6 * HOUR)
    done = HOUR * 1000 // 4 if wattle == 5 else 0
    kept = (replace(WOVEN, done=done),) if wattle == 5 else (WOVEN, WOVEN)
    assert loop.economy.orders.queue == kept and there(loop.economy, "planks") == 1 and on(loop) == {PLAYER: {"dig": 1}}
    loop.economy = replace(loop.economy, stores={**loop.economy.stores, WATTLE: put(0, loop.economy.time)})
    through(loop, 6 * HOUR + 1)
    assert on(loop) == {PLAYER: {"weave": 1}} and loop.economy.orders.queue == (replace(kept[0], done=done + 1000), *kept[1:])


TOWNS = {
    "still": lambda: ruled(weaving(), FILL, SAW), "drawn": lambda: ruled(weaving(lost("wattle", 1)), FILL),
    "queued": lambda: ruled(weaving(lost("wattle", 1)), queue=(WOVEN,) * 5), "both": lambda: ruled(weaving(lost("wattle", 2), makes={"wattle": 4, "cord": 2}), FILL),
    "need": lambda: ruled(warmed(lost("warmth", 1), lost("wattle", Fraction(1, 7))), TapRule(NeedIs(StateId("cold")), WEAVE), warmth=1),
}


@pytest.mark.parametrize("name", TOWNS)
@pytest.mark.parametrize("cut", [1, 1799, HOUR, HOUR + 1, 4500, 3 * HOUR + 7])
def test_cut_anywhere_the_save_is_the_same(name: str, cut: int) -> None:
    whole, parts = (through(TOWNS[name](), at) for at in (HOURS * HOUR, cut))
    for to in range(cut, HOURS * HOUR, cut * 7 + 1000):
        through(parts, to)
    through(parts, HOURS * HOUR)
    assert whole.now().town.economy == parts.now().town.economy
