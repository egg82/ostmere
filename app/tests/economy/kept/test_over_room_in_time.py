"""847 and EN55 over time: a store past its room loses nothing for being over, and its hourly makers start again as it is back at it."""
import random
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Fact, Facts, Name, Value
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.economy.loop import Asks, Loop
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import dawn
from ashfall_app.engine.core.ids import StoreId
from tests.economy.small import HOUR, OPEN, Played, begun, line, pinned, rate, small, there, through, went
from tests.economy.test_split_spans import NIGHTS
from tests.economy.towns import facts_of, holding, past

FACTS: dict[Name, Value] = {**NIGHTS, **{(Fact.OPENED, s): True for s in ("ii-1", "ii-4", "ii-5", "iii-1")}, (Fact.SEEN, "I2"): True,
                            (Fact.SEEN, "first_shift"): True, (Fact.STATE, "hall_down"): True, (Fact.STATE, "nest_way"): "empty"}
"""The stores are under covers, so that a quarter of the meals spoils at each dawn."""
BEGINS, ROOM, FOOD_ROOM = 1234, 72, 36
MAKERS = {"cut_wood": 1, "dig_roots": 1, "walk_snares": 1, "cook_pot": 1}
NO_DIG = {name: n for name, n in MAKERS.items() if name != "dig_roots"}
DAWN = 86_400
END = DAWN + 2 * HOUR


def over_room(made: Catalogue, stops: list[int], hands: dict[str, int] = MAKERS) -> Economy:
    """Every food and wood past its room, and stone that nothing here draws on, through each dawn up to the last stop."""
    economy = past(holding(BEGINS, dry_wood=75, damp_wood=75, roots=75, meat=39, meals=38, stones=90, lamp_nights=20), "iv-5/r_oil_start")
    given = FACTS
    for stop in sorted({*stops, *(d for d in (DAWN,) if d <= stops[-1])}):
        loop = through(Played(economy, made, given, Asks(lambda _: pinned(hands))), stop)
        given = loop.given
        economy = dawn(loop.economy, made, facts_of(made, given), frozenset(), 1).economy if stop == DAWN else loop.economy
    return economy


@pytest.fixture(scope="module")
def back(made: Catalogue) -> int:
    """The second that the roots, which nothing digs, are no more than the room."""
    seen: list[tuple[int, Fraction]] = []
    start = over_room(made, [BEGINS], NO_DIG)
    Played(start, made, FACTS, Asks(lambda _: pinned(NO_DIG))).run(DAWN - 1, seen=lambda at: seen.append(
        (at.town.economy.time, there(at.town.economy, "roots"))))
    return next(time for time, roots in seen if roots <= ROOM)


def test_the_diggers_start_again_the_second_the_roots_are_back_at_their_room(made: Catalogue, back: int) -> None:
    assert BEGINS + HOUR < back
    assert there(over_room(made, [back - 1], NO_DIG), "roots") > ROOM
    for at in (back - 1, back):
        assert there(over_room(made, [at]), "roots") == there(over_room(made, [at], NO_DIG), "roots")
    assert there(over_room(made, [back + 1]), "roots") == ROOM > there(over_room(made, [back + 1], NO_DIG), "roots")
    later = back + HOUR
    assert there(over_room(made, [later]), "roots") == ROOM > there(over_room(made, [later], NO_DIG), "roots")


@pytest.mark.parametrize("seed", range(2))
def test_a_store_past_its_room_settles_the_same_in_one_step_and_in_thirty(made: Catalogue, back: int, seed: int) -> None:
    rng = random.Random(seed)
    stops = {back - 1, back, back + 1, *rng.sample(range(BEGINS + 1, END), 25), DAWN}
    whole = over_room(made, [END])
    assert over_room(made, [*sorted(stops), END]) == whole
    assert there(whole, "stones") == 90


def test_the_meals_past_their_room_spoil_by_their_share_and_no_more(made: Catalogue) -> None:
    night = holding(86_400, meals=90)
    after = [there(dawn(night, made, facts_of(made, given), frozenset(), 1).economy, "meals") for given in (NIGHTS, FACTS)]
    assert after[1] == after[0] * 3 / 4 > FOOD_ROOM


def test_a_room_that_grows_and_shrinks_under_what_is_over_it_takes_nothing() -> None:
    """Ten in the small room, forty in the big one; one an hour is drawn, and two are dug."""
    big = (Fact.STATE, "big")
    roomy = rate("roomy", On.CAP, "stone", 40, Per.STANDING, Do.SET, when=Atom(Fact.STATE, "big"))
    tight = rate("tight", On.CAP, "stone", 10, Per.STANDING, Do.SET)
    made = small(tight, roomy, rate("used", On.NEED, "stone", 1), cards=(line("dig", {"stone": 2}),))

    def on(economy: Economy, is_big: bool, hours: int) -> Economy:
        return went(begun(economy, made, {**OPEN, big: is_big}, {"dig": 1}), hours).economy

    over = on(holding(stone=30), False, 5)
    assert there(over, "stone") == 25
    assert there(on(over, True, 5), "stone") == 30
    assert there(on(on(over, True, 20), False, 5), "stone") == 35
    assert there(on(on(over, True, 20), False, 40), "stone") == 10


def test_two_towns_that_differ_in_how_far_over_they_are_each_cross_at_their_own_second() -> None:
    made = small(rate("tight", On.CAP, "stone", 10, Per.STANDING, Do.SET), rate("used", On.NEED, "stone", 1), cards=(line("dig", {"stone": 2}),))
    facts, asks = facts_of(made, OPEN), Asks(lambda _: pinned({"dig": 1}))
    far = through(Played(holding(stone=40), made, OPEN, asks), 1).economy

    def run(economy: Economy, told: Facts, hours: int) -> Economy:
        loop = Loop(economy, made, told, asks)
        loop.now()
        while loop.run(economy.time + hours * HOUR) is not None:
            pass
        loop.now()
        return loop.economy

    near = replace(far, stores={StoreId("stone"): replace(far.stores[StoreId("stone")], start_value=far.stores[StoreId("stone")].start_value * 3 // 8)})
    run(far, facts, 0)
    first = Loop(near, made, facts, asks)
    first.now()
    assert first.settled.hit is not None, "near is settled by what far came to rest as"
    got = run(near, facts, 8)
    assert got == run(near, facts_of(made, OPEN), 8)
    assert there(got, "stone") == 10 and there(run(far, facts, 8), "stone") == there(far, "stone") - 8
