"""What a raid on the road takes, and what of it waits to be told (EN68, EN141)."""
from collections.abc import Mapping

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import StateId
from ashfall_app.economy.steps import RaidsTold, apply, town
from ashfall_app.engine.core.units import QUANTITY_SCALE
from tests.economy.nights.road import ROAD_TOWN, dawns
from tests.economy.nights.test_road_where import BOTH, FOOD, WOOD
from tests.economy.small import there
from tests.economy.towns import facts_of, holding

TRIED: Mapping[Name, Value] = {**BOTH, (Fact.SEEN, "Y8"): True}
HALF: Mapping[Name, Value] = {**TRIED, (Fact.DONE, "carry_half"): True}


@pytest.mark.parametrize(("more", "count", "meals", "charwood"), [
    ({}, 3, 900, 852), (FOOD, 5, 900, 804), (WOOD, 3, 900, 900), (WOOD, 5, 852, 900),
    (BOTH, 8, 900, 900), (TRIED, 5, 900, 900), (TRIED, 8, 804, 900)])
def test_a_raid_takes_a_full_one_off_the_store_where_it_goes(
        made: Catalogue, more: Mapping[Name, Value], count: int, meals: int, charwood: int) -> None:
    """Nothing goes from the larder before Y8."""
    last = dawns(made, holding(meals=900, charwood=900), count, more)[-1]
    assert (there(last, "meals"), there(last, "charwood")) == (meals, charwood)


def test_it_takes_no_more_than_is_there(made: Catalogue) -> None:
    assert [there(e, "meals") for e in dawns(made, holding(meals=60, charwood=900), 8, TRIED)[-3:]] == [60, 12, 0]


def test_with_half_of_it_outside_it_reaches_the_other_half(made: Catalogue) -> None:
    """What is outside loses some every night, so the half is of what is there at that dawn."""
    last = dawns(made, holding(meals=60, charwood=900), 7, HALF)[-1]
    place, store, took = last.raids.untold[-1]
    whole = took // QUANTITY_SCALE
    assert (place, store) == ("larder", "meals") and 0 < whole == int((there(last, "meals") + whole) / 2)


def test_each_raid_is_told_by_itself_and_says_what_it_took(made: Catalogue) -> None:
    facts = facts_of(made, {**ROAD_TOWN, **WOOD})
    economy, said = dawns(made, holding(meals=900, charwood=900), 5, WOOD)[-1], list[object]()
    for _ in range(3):
        now = town(economy, made, facts).facts
        said.append((now.value((Fact.STATE, StateId("raid_took"))), now.value((Fact.STATE, StateId("gate_raided")))))
        economy = apply(economy, made, facts, (RaidsTold(1),)).economy
    assert said == [(None, False), ("food", False), (None, False)]


def test_a_larder_raid_that_got_nothing_is_the_larders(made: Catalogue) -> None:
    economy = apply(dawns(made, holding(meals=900, charwood=900), 7, BOTH)[-1], made, facts_of(made, {**ROAD_TOWN, **BOTH}), (RaidsTold(2),)).economy
    assert town(economy, made, facts_of(made, {**ROAD_TOWN, **BOTH})).facts.value((Fact.STATE, StateId("raid_took"))) == "larder"
