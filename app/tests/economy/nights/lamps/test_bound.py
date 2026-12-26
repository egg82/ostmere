"""How many of the road's lamps are bound, and how many are plain ones standing in, counted as each stretch is lit (EN13)."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.effects import StateTarget
from ashfall_app.design.ids import PLAYER, StateId
from ashfall_app.economy.fires import fired
from ashfall_app.economy.hands.claims import parts_of
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.nights.counted import COUNTED
from ashfall_app.economy.settling.counts import count_of
from ashfall_app.economy.state import CardState, Economy
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from tests.economy.towns import facts_of, holding

SILVER = StoreId("silver")
LODGE: dict[Name, Value] = {(Fact.OPENED, "iv-7"): True, (Fact.DONE, "first_pour"): True, (Fact.SEEN, "north_gate"): True,
                            (Fact.STATE, "o_cold"): "lodge",
                            (Fact.STATE, "o_cold_page"): "store", (Fact.STATE, "lodge_mix"): "plain"}
"""The working is paid for, so no silver goes to it."""


def town(made: Catalogue, economy: Economy, facts: Mapping[Name, Value]) -> Loop:
    return Loop(economy, made, facts_of(made, facts))


def stored(economy: Economy, stones: int) -> Economy:
    """The town with this many ward-stones in the store, whatever was there."""
    return replace(economy, stores={**economy.stores, **holding(ward_stones=stones).stores})


def lit(made: Catalogue, economy: Economy, card: str, lamps: Mapping[int, int], mix: str = "plain", **more: Value) -> Economy:
    """The card has just finished: its marks have put `lamps` on the road."""
    state = CardState(stage=1, owed=True, settings={StateId("lodge_mix"): mix})
    facts = LODGE | {(Fact.STATE, f"lamps_{n}"): count for n, count in lamps.items()}
    facts |= {(Fact.STATE, name): value for name, value in more.items()}
    economy = replace(economy, cards={**economy.cards, CardId(card): state})
    return fired(town(made, economy, facts).now().town)


def counted(economy: Economy) -> tuple[Value, Value]:
    return COUNTED["lamps_bound"](economy), COUNTED["lamps_plain"](economy)


def silver(economy: Economy) -> int:
    return amount_in(economy, SILVER) // QUANTITY_SCALE


@pytest.mark.parametrize("mix", ["plain", "dim"])
@pytest.mark.parametrize(("stones", "bound"), [(10, 4), (9, 3), (6, 3), (1, 1), (0, 0)])
def test_the_stones_bind_one_more_for_each_lamp_and_the_rest_are_as_the_card_was_set(made: Catalogue, mix: str, stones: int,
                                                                                     bound: int) -> None:
    after = lit(made, holding(ward_stones=stones), "road_1", {1: 4}, mix)
    assert counted(after) == (bound, 4 - bound if mix == "plain" else 0)


def test_silver_stands_for_a_stone_at_three_and_the_stones_leave_the_store(made: Catalogue) -> None:
    short = lit(made, holding(silver=17, ward_stones=1), "road_1", {1: 4})
    assert counted(short) == (3, 1) and silver(short) == 2, "one stone and five in silver, at three a stone"
    assert amount_in(short, StoreId("ward_stones")) == 0


def test_a_stretch_lit_earlier_keeps_what_it_had_and_its_stones_are_spent(made: Catalogue) -> None:
    first = lit(made, holding(ward_stones=1), "road_1", {1: 2}, "dim")
    assert counted(first) == (1, 0)
    second = lit(made, first, "road_2", {1: 2, 2: 2}, "plain")
    assert counted(second) == (1, 2), "the one stone is under the first lamp, and the first stretch's dim one stays dim"
    third = lit(made, stored(second, 5), "road_3", {1: 2, 2: 2, 3: 2})
    assert counted(third) == (3, 2), "five: the second lamp takes two and the third takes three"


def test_the_road_filled_in_counts_the_new_lamps_alone(made: Catalogue) -> None:
    first = lit(made, holding(ward_stones=3), "road_1", {1: 2})
    filled = lit(made, stored(first, 10), "fill_in", {1: 4})
    assert counted(first) == (2, 0) and counted(filled) == (4, 0)
    assert amount_in(filled, StoreId("ward_stones")) // QUANTITY_SCALE == 3, "the third lamp takes three and the fourth four"


def test_without_the_lodge_nothing_is_bound_or_taken(made: Catalogue) -> None:
    after = lit(made, holding(silver=9, ward_stones=1), "road_1", {1: 4}, o_cold="beacon")
    assert counted(after) == (None, None) and silver(after) == 9


def test_one_step_counts_as_many_do(made: Catalogue) -> None:
    after = lit(made, holding(silver=30, ward_stones=2), "road_1", {1: 4})
    facts = LODGE | {(Fact.STATE, "lamps_1"): 4}
    once, many = town(made, after, facts), town(made, after, facts)
    once.run(2 * 86_400)
    for hour in range(1, 49):
        many.run(hour * 3_600)
    assert counted(once.economy) == counted(many.economy) == (4, 0)
    assert silver(once.economy) == silver(many.economy) == 6


def taken(made: Catalogue, rate: str, economy: Economy, **more: Value) -> float:
    """The percent of the player's day that the rate has, or for a season's rate the days it has."""
    facts = LODGE | {(Fact.STATE, "lamps_1"): 4} | {(Fact.STATE, name): value for name, value in more.items()}
    loop = town(made, economy, facts)
    return float(sum(p.of_day for p in parts_of(loop.now().town, (PLAYER,), {}, set()).get(PLAYER, ()) if p.source == rate)) * 100


@pytest.mark.parametrize(("stones", "percent"), [(10, 0), (3, 4), (0, 8)])
def test_each_plain_lamp_standing_in_takes_two_in_a_hundred(made: Catalogue, stones: int, percent: int) -> None:
    after = lit(made, holding(ward_stones=stones), "road_1", {1: 4})
    assert taken(made, "iv-7/r_lodge_plain_share", after) == percent


def test_a_town_that_counted_nothing_is_charged_nothing(made: Catalogue) -> None:
    assert taken(made, "iv-7/r_lodge_plain_share", holding()) == 0


@pytest.mark.parametrize(("stones", "bound"), [(10, 4), (3, 2), (0, 0)])
def test_each_bound_lamp_is_bound_again_each_drift(made: Catalogue, stones: int, bound: int) -> None:
    after = lit(made, holding(ward_stones=stones), "road_1", {1: 4})
    at = town(made, after, LODGE | {(Fact.STATE, "lamps_1"): 4}).now().town
    assert count_of(StateTarget(StateId("lamps_bound")), at.economy, at.facts, ()) == bound


@pytest.mark.parametrize(("out", "left"), [(0, 4), (3, 1), (4, 0), (12, 0)])
def test_734_a_bound_lamp_that_is_out_is_not_counted(made: Catalogue, out: int, left: int) -> None:
    after = lit(made, holding(ward_stones=10), "road_1", {1: 4})
    at = town(made, after, LODGE | {(Fact.STATE, "lamps_1"): 4, (Fact.STATE, "lamps_dark"): out}).now().town
    assert count_of(StateTarget(StateId("lamps_bound")), at.economy, at.facts, ()) == left
