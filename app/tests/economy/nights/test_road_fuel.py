"""The carts of fuel that go out to the post, and the raids that take them (EN160)."""
from collections.abc import Mapping

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import StateId
from ashfall_app.economy.nights.road import ahead
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import measure, town
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from tests.economy.nights.road import ROAD_TOWN, aboard, dawns
from tests.economy.nights.test_road_bend import BEND, LINE, guard
from tests.economy.nights.test_road_where import FOOD, WOOD
from tests.economy.small import there
from tests.economy.towns import facts_of, holding

FUEL: Mapping[Name, Value] = {(Fact.OPENED, "iii-5"): True, (Fact.SEEN, "news"): True, (Fact.STATE, "seam"): "held",
                              (Fact.STATE, "post_way"): "keep", (Fact.STATE, "nicholas_is"): "post", (Fact.STATE, "fuel_way"): "one"}
CHARCOAL = StoreId("charcoal")


def counted(made: Catalogue, economy: Economy) -> tuple[Value, ...]:
    now = measure(economy, made, facts_of(made, ROAD_TOWN))
    return now[StateId("cart_gone")], now[StateId("carts_gone")]


def stolen(economy: Economy) -> list[tuple[str, str | None, int]]:
    return [(str(place), store, n // units(1)) for place, store, n in economy.raids.untold]


def test_a_raid_for_the_food_going_out_takes_the_fuel_and_nothing_of_the_towns(made: Catalogue) -> None:
    out = dawns(made, holding(meals=900, charcoal=900), 5, FUEL, cart=96)
    assert [counted(made, e) for e in (holding(), out[2], out[4])] == [(False, False), (True, False), (True, True)]
    assert stolen(out[4]) == [("food", "charcoal", 96)] * 2 and there(out[4], "meals") == there(out[4], "charcoal") == 900
    assert measure(out[4], made, facts_of(made, ROAD_TOWN))[StateId("raid_took")] == "food"


@pytest.mark.parametrize("more", [{(Fact.STATE, "post_way"): "home"}, {(Fact.STATE, "seam"): "lost"}, {(Fact.SEEN, "sold"): True},
                                  {(Fact.STATE, "fuel_way"): "none"}])
def test_while_the_post_is_sent_none_the_cart_has_food_on_it(made: Catalogue, more: Mapping[Name, Value]) -> None:
    last = dawns(made, holding(meals=900), 3, {**FUEL, **more})[-1]
    assert stolen(last) == [("food", "meals", 48)] and counted(made, last) == (False, False) and there(last, "meals") == 852


def test_a_cart_of_peat_loses_what_its_own_rate_says(made: Catalogue) -> None:
    peat: Mapping[Name, Value] = {**FUEL, (Fact.STATE, "fuel_way"): "peat"}
    last = dawns(made, holding(meals=900), 3, peat, cart=58)[-1]
    said = ahead(town(aboard(holding(meals=900), 58), made, facts_of(made, {**ROAD_TOWN, **peat})))
    assert stolen(last) == [("food", "charcoal", 58)] and counted(made, last) == (True, False)
    assert said is not None and dict(said.takes) == {CHARCOAL: units(58)} and said.fuel


@pytest.mark.parametrize(("has", "lost"), [(40, 40), (192, 96)])
def test_a_raid_takes_what_is_on_the_cart_and_no_more_than_one_load(made: Catalogue, has: int, lost: int) -> None:
    out = dawns(made, holding(meals=900), 3, FUEL, cart=has)[-1]
    said = ahead(town(aboard(holding(meals=900), has), made, facts_of(made, {**ROAD_TOWN, **FUEL})))
    assert stolen(out) == [("food", "charcoal", lost)] and said is not None and dict(said.takes) == {CHARCOAL: units(lost)}
    assert [(load.amount) for load in out.loads] == []


def test_with_no_cart_out_a_raid_takes_neither_fuel_nor_food(made: Catalogue) -> None:
    last = dawns(made, holding(meals=900), 3, FUEL)[-1]
    said = ahead(town(holding(meals=900), made, facts_of(made, {**ROAD_TOWN, **FUEL})))
    assert stolen(last) == [] and counted(made, last) == (False, False) and there(last, "meals") == 900
    assert said is not None and not said.takes


@pytest.mark.parametrize("more", [FOOD, {**LINE, **guard("escort")}])
def test_one_that_is_turned_away_takes_no_fuel(made: Catalogue, more: Mapping[Name, Value]) -> None:
    last = dawns(made, holding(meals=900), 3, {**FUEL, **more}, cart=96)[-1]
    assert stolen(last) == [("food", None, 0)] and counted(made, last) == (False, False)


def test_the_forecast_names_what_stands_before_the_fuel_and_that_it_turns_it_away(made: Catalogue) -> None:
    said = ahead(town(aboard(holding(meals=900), 96), made, facts_of(made, {**ROAD_TOWN, **FUEL, **LINE, **guard("escort")})))
    assert said is not None and (said.standing, said.turned, said.fuel) == (("escort",), True, True) and not said.takes


def test_a_raid_for_the_wood_coming_home_finds_no_fuel(made: Catalogue) -> None:
    last = dawns(made, holding(meals=900, charwood=900), 3, FUEL, cart=96)[-1]
    assert stolen(last) == [("wood", "charwood", 48)] and counted(made, last) == (False, False)


def test_the_raid_at_the_bend_takes_food_all_the_same(made: Catalogue) -> None:
    last = dawns(made, holding(meals=900), 3, {**FUEL, **BEND}, cart=96)[-1]
    assert stolen(last) == [("food", "meals", 48)] and counted(made, last) == (False, False)


def test_the_forecast_says_the_fuel(made: Catalogue) -> None:
    said = [ahead(town(aboard(holding(meals=900, charwood=900), 96), made, facts_of(made, {**ROAD_TOWN, **FUEL, **more}))) for more in (WOOD, BEND)]
    assert [dict(a.takes) for a in said if a] == [{}, {StoreId("meals"): units(48)}]
    alone = ahead(town(aboard(holding(meals=900), 96), made, facts_of(made, {**ROAD_TOWN, **FUEL})))
    assert alone is not None and (alone.place, dict(alone.takes)) == ("food", {CHARCOAL: units(96)})


def test_raiders_weigh_the_fuel_on_the_cart_and_not_the_meals_in_store(made: Catalogue) -> None:
    """Its leg is worth all that one raid can take (EN160)."""
    for meals, charwood in ((0, 0), (1, 20)):
        out = dawns(made, holding(meals=meals, charwood=charwood), 3, FUEL, cart=96)[-1]
        said = ahead(town(aboard(holding(meals=meals, charwood=charwood), 96), made, facts_of(made, {**ROAD_TOWN, **FUEL})))
        assert stolen(out) == [("food", "charcoal", 96)] and said is not None and said.place == "food"


def test_a_fuel_cart_is_a_cart_on_the_line(made: Catalogue) -> None:
    up: Mapping[Name, Value] = {**FUEL, (Fact.SEEN, "carried_up"): True}
    assert measure(dawns(made, holding(meals=900), 3, up, cart=96)[-1], made, facts_of(made, ROAD_TOWN))[StateId("cart_lost")]
