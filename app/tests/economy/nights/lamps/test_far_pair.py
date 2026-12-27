"""The road's lamps as they burn (EN129), a dark far pair off the need, and the far pair's own tank (EN130)."""
import json
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.effects import Measured, StateTarget
from ashfall_app.design.ids import EffectId, StateId
from ashfall_app.economy.settling.counts import count_of
from ashfall_app.economy.hands.claims import number_for
from ashfall_app.economy.stores import number_of, put, stocked
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from tests.economy.nights.lamps.test_lamps_after import far
from tests.economy.small import Played, begun, there, went
from tests.economy.test_dusk import FOG, dark, lit, needs, next_dawn
from tests.economy.towns import holding, past

ROAD: dict[Name, Value] = {**FOG, (Fact.OPENED, "iv-7"): True, (Fact.SEEN, "north_gate"): True,
                           **{(Fact.STATE, f"lamps_{n}"): 2 for n in (1, 2, 3)}}
"""Six plain lamps stand on the road, two lamp-nights each."""
FULL = {f"lamps_{n}": 4 for n in (1, 2, 3)}
"""A lamp at every one of the twelve cairns."""
GONE = {"o_press_on": "carry", "lamps_gone": 3}
"""Three lamps are out, and no crew has stood plain ones in."""
RELIT = {"o_press_on": "back", "lamps_gone": 3}
PAIR = 4
"""What the far two of them burn in a night."""


def told(**states: Value) -> Mapping[Name, Value]:
    return {**ROAD, **{(Fact.STATE, name): value for name, value in states.items()}}


def north(made: Catalogue, oil: int, tank: int = 0, facts: Mapping[Name, Value] = ROAD, **tallies: int) -> Played:
    stores = {"lamp_nights": oil} | ({"far_oil": tank} if tank else {})
    economy = replace(holding(**stores), tallies={f"lodge:{name}": n for name, n in tallies.items()})
    return begun(past(economy, "iv-5/r_oil_start"), made, facts)


def whole(made: Catalogue) -> Fraction:
    """A night of the town's lamps and of all six on the road, the mine's face open."""
    return needs(made)[0] + 3 * PAIR


def road(loop: Played) -> Fraction:
    """What the road's lamps take of the town's store in a night, as the sheets count it."""
    return sum((n for source, n in lit(loop).items() if source.startswith("iv-7/")), Fraction(0)) * 12


@pytest.mark.parametrize(("facts", "night"), [
    (ROAD, 12), (told(spacing="every"), 12), (told(**FULL), 24), (told(lamps_lit="second"), 6),
    (told(o_cold="carry"), 6), (told(o_cold="beacon"), 4), (told(o_cold="beacon", dimmed="two"), Fraction(8, 3))])
def test_the_road_burns_for_the_lamps_that_are_lit(made: Catalogue, facts: Mapping[Name, Value], night: Fraction) -> None:
    assert road(went(north(made, 200, facts=facts), 13)) == night


def test_a_dark_far_pair_is_off_the_need(made: Catalogue) -> None:
    loop = went(north(made, int(whole(made)) - 1), 13)
    assert "oil_low" in dark(loop) and far(loop) == "dark"
    assert road(loop) <= 12 - PAIR


def night_after(loop: Played) -> Played:
    """The same hour of the next day."""
    return went(next_dawn(went(loop, 11)), 13)


def test_both_stores_running_out(made: Catalogue) -> None:
    """The town's store is short of the road every night. The tank has two nights of the far pair, and then `oil_low`."""
    loop = went(north(made, int(whole(made)) - 1, 2 * PAIR + 1), 13)
    assert "oil_low" not in dark(loop) and far(loop) == "lit" and there(loop.economy, "far_oil") == PAIR + 1
    assert road(loop) == 12 - PAIR, "the pair burns its own, so the town's store feeds the other four"
    loop = night_after(loop)
    assert "oil_low" not in dark(loop) and there(loop.economy, "far_oil") == 1
    loop = night_after(loop)
    assert "oil_low" in dark(loop) and far(loop) == "dark" and there(loop.economy, "far_oil") == 1, "under a night of the pair's"


def test_the_tank_is_left_alone_while_the_town_can_feed_them(made: Catalogue) -> None:
    loop = went(north(made, int(whole(made)), 30), 13)
    assert "oil_low" not in dark(loop) and there(loop.economy, "far_oil") == 30 and road(loop) == 12


def test_a_dark_pair_stays_dark_with_a_tank_filled_since(made: Catalogue) -> None:
    loop = went(north(made, 0), 13)
    assert far(loop) == "dark"
    economy = replace(loop.economy, stores={**loop.economy.stores, StoreId("reserve_oil"): put(units(120), loop.economy.time)})
    loop = went(begun(economy, made, told(o_floor="count")), 0)
    assert there(loop.economy, "far_oil") == 15 and there(loop.economy, "lamp_nights") == 0, "the floor's oil is the tank's"
    assert there(loop.economy, "reserve_oil") == 105
    loop = went(next_dawn(went(loop, 11)), 13)
    assert "oil_low" in dark(loop) and far(loop) == "dark" and there(loop.economy, "far_oil") == 15, "a dark pair's tank doesn't light it"


def test_one_long_step_over_the_tank_equals_many_short_ones(made: Catalogue) -> None:
    oil = int(whole(made)) - 1
    long = went(north(made, oil, 30), 20)
    short = north(made, oil, 30)
    for _ in range(20):
        short = went(short, 1)
    assert long.economy == short.economy and there(long.economy, "far_oil") == 30 - PAIR


def test_a_town_saved_with_no_tank_has_an_empty_one(made: Catalogue) -> None:
    old = holding(lamp_nights=0)
    assert stocked(old, made).stores[StoreId("far_oil")].start_value == 0
    loop = went(north(made, 0), 13)
    assert StoreId("far_oil") not in loop.economy.stores and far(loop) == "dark" and "oil_low" in dark(loop)


def test_the_nights_the_share_is_said_to_have_lasted_are_the_nights_it_lasts() -> None:
    """720: 15 lamp-nights, whole nights of the far two."""
    rows = [json.loads(line) for line in (Path(__file__).parents[5] / "content/reset/sheets/sums-2.jsonl").read_text().splitlines()]
    row = next(r for r in rows if r["from"] == "nights the share lasted, from iv-7's table")
    said = {case["when"]: int(case["source"]) for case in row["source"]}
    assert said == {"o_cold=carry": 15 // (PAIR // 2), "o_cold=beacon": 15 * 3 // PAIR, "always": 15 // PAIR}


def counted(made: Catalogue, target: str, states: Mapping[str, Value]) -> int:
    town = north(made, 200, facts=told(**states)).now().town
    return count_of(Measured(target), town.economy, town.facts, made.crews)


@pytest.mark.parametrize(("states", "lamps"), [
    ({f"lamps_{n}": 0 for n in (1, 2, 3)}, 0), ({"lamps_1": 4, "lamps_2": 2, "lamps_3": 1}, 7), ({"spacing": "every"}, 6),
    (FULL, 12), ({**FULL, "lamps_lit": "second"}, 6), ({**FULL, **GONE}, 9), ({**FULL, **GONE, "lamps_lit": "second"}, 3),
    ({**FULL, **GONE, "lamps_gone": 12, "lamps_lit": "second"}, 0), ({**FULL, **RELIT}, 12),
    ({**FULL, "site_is": "hollow", "walls_up": 5}, 12)])
def test_the_lamps_on_the_road_are_those_that_stand_less_those_that_are_out(made: Catalogue, states: Mapping[str, Value], lamps: int) -> None:
    """722 and 724."""
    assert counted(made, "game:road_lamps", states) == lamps == counted(made, "game:road_lamps_bright", states)


def test_the_dark_pair_is_among_the_lamps_that_are_out(made: Catalogue) -> None:
    for states, lamps in (({}, 10), (GONE, 9)):
        town = north(made, 0, facts=told(**FULL, **states))
        assert far(went(town, 13)) == "dark"
        now = town.now().town
        assert count_of(Measured("game:road_lamps"), now.economy, now.facts, made.crews) == lamps
    for counted, states, plain in ((4, {}, 4), (4, GONE, 1), (2, GONE, 0)):
        now = north(made, 200, facts=told(**FULL, **states), plain=counted).now().town
        assert count_of(StateTarget(StateId("lamps_plain")), now.economy, now.facts, made.crews) == plain


def test_the_plain_lamps_that_stand_in_are_not_the_players_to_keep_going(made: Catalogue) -> None:
    """Until the road is relit, and for `r_beacon_share` alone."""
    town = north(made, 200, facts=told(**FULL, **RELIT, o_cold="beacon")).now().town
    share, oil = (made.effects[EffectId(name)] for name in ("iv-7/r_beacon_share", "iv-7/r_beacon_oil"))
    assert number_for(town, share) == 9 and number_of(town, share.each) == 12
    assert number_for(town, oil) == number_of(town, oil.each)
    done = north(made, 200, facts={**told(**FULL, **RELIT), (Fact.DONE, "relight_road"): True}).now().town
    assert number_for(done, share) == 12
