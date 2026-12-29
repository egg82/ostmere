"""What a raid on the road takes, and what of it waits to be told (EN68, EN141)."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import PlaceId, StateId
from ashfall_app.design.records import Slot
from ashfall_app.economy.steps import RaidsTold, apply, measure, town
from ashfall_app.engine.core.units import QUANTITY_SCALE
from tests.economy.nights.road import ROAD_TOWN, dawns, raids_on
from tests.economy.nights.test_road_where import BOTH, BURNED, FOOD, SAFE, WOOD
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


COVERS: Mapping[Name, Value] = {**BOTH, **BURNED, (Fact.OPENED, "ii-6"): True}


@pytest.mark.parametrize(("more", "took"), [
    (BOTH, []), (TRIED, [48, 48]), (COVERS, [48, 48]), ({**COVERS, (Fact.DONE, "carry_half"): True}, [48, 48]), ({**COVERS, **SAFE}, [])])
def test_the_larder_before_y8_after_it_after_the_fire_and_once_it_is_safe(made: Catalogue, more: Mapping[Name, Value], took: list[int]) -> None:
    """Both carts are guarded, so the last two of four go there."""
    untold = dawns(made, holding(meals=900, charwood=900), 8, more)[-1].raids.untold
    assert [n // QUANTITY_SCALE for place, _, n in untold if place == "larder"] == took


def test_all_the_food_under_the_covers_is_in_reach(made: Catalogue) -> None:
    """A third of a full raid is left, and all of it goes."""
    before, last = dawns(made, holding(meals=20, charwood=900), 7, COVERS)[-2:]
    assert 0 < there(before, "meals") < 48 and int(there(last, "meals")) == 0


def test_a_raid_under_the_covers_is_told_by_its_own_line(made: Catalogue) -> None:
    facts = {**ROAD_TOWN, **COVERS}
    economy = apply(dawns(made, holding(meals=900, charwood=900), 7, COVERS)[-1], made, facts_of(made, facts), (RaidsTold(2),)).economy
    lines = [line for line in made.lines[Slot.RAID] if line.id in ("raid.1470", "raid.1471")]
    assert [line.id for line in lines if town(economy, made, facts_of(made, facts)).facts.holds(line.when)] == ["raid.1471"]
    # also where the larder is safe by the visit (EN68)
    assert [line.id for line in lines if town(economy, made, facts_of(made, {**facts, **SAFE})).facts.holds(line.when)] == ["raid.1471"]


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


def test_one_that_an_older_save_kept_though_it_got_nothing_is_told_as_one_turned_away(made: Catalogue) -> None:
    economy = holding(meals=900)
    economy = replace(economy, raids=replace(economy.raids, untold=((PlaceId("larder"), None, 0),)))
    assert measure(economy, made, facts_of(made, ROAD_TOWN))[StateId("raid_took")] is None


def test_one_that_cant_get_in_is_used_up_and_nobody_tells_of_it(made: Catalogue) -> None:
    out = dawns(made, holding(meals=900, charwood=900), 8, BOTH)
    assert len(raids_on(out)) == 4 and there(out[-1], "meals") == 900
    assert [place for place, _, _ in out[-1].raids.untold] == ["wood", "food"], "what turned one away is told"
