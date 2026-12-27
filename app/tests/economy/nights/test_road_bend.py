"""The raids that go to the bend and to the camp, whatever the worths say (EN160)."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import BillId, StateId
from ashfall_app.economy.nights.raids import ROAD
from ashfall_app.economy.nights.road import ahead
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import measure, town
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from tests.economy.nights.road import ROAD_TOWN, dawns, raids_on
from tests.economy.nights.test_road_where import BOTH, FOOD, went
from tests.economy.small import there
from tests.economy.towns import facts_of, holding

BEND: Mapping[Name, Value] = {(Fact.OPENED, "iii-8"): True, (Fact.STATE, "posts_way"): "follow", (Fact.STATE, "city_open"): True}
CAMP: Mapping[Name, Value] = {(Fact.OPENED, "iii-8"): True, (Fact.STATE, "pair_at"): "camp"}
WATCH: Mapping[Name, Value] = {(Fact.OPENED, "iii-8"): True, (Fact.STATE, "pair_at"): "post",
                              (Fact.STATE, "stockade_at"): "near", (Fact.STATE, "camp_at"): "near"}
PINS: Mapping[Name, Value] = {(Fact.OPENED, "iii-2"): True, (Fact.DONE, "iron_pins"): True}
LINE: Mapping[Name, Value] = {(Fact.OPENED, "iv-4"): True}
CUT: Mapping[Name, Value] = {**LINE, (Fact.SEEN, "poles_cut"): True}
FULL = {"meals": 900, "charwood": 900}


def guard(kind: str) -> Mapping[Name, Value]:
    return {(Fact.STATE, "guard_line"): kind}


def after(made: Catalogue, more: Mapping[Name, Value], count: int = 8, **stores: int) -> Economy:
    return dawns(made, holding(**(stores or FULL)), count, more)[-1]


def test_the_first_of_a_period_goes_to_the_bend_and_the_rest_by_the_worths(made: Catalogue) -> None:
    last = after(made, BEND)
    assert went(last) == ["food", "wood", "wood", "wood"] and (there(last, "meals"), there(last, "charwood")) == (852, 756)


@pytest.mark.parametrize("more", [{**BEND, (Fact.STATE, "city_open"): False}, {**BEND, (Fact.STATE, "posts_way"): "straight"}])
def test_none_goes_there_before_the_city_is_open_or_with_the_posts_straight(made: Catalogue, more: Mapping[Name, Value]) -> None:
    assert went(after(made, more)) == ["wood"] * 4


@pytest.mark.parametrize("more", [BOTH, PINS])
def test_nothing_on_the_road_to_the_post_stops_it_or_is_used_up_by_it(made: Catalogue, more: Mapping[Name, Value]) -> None:
    first = after(made, {**BEND, **more}, 3)
    assert went(first) == ["food"] and there(first, "meals") == 852 and not first.raids.spent_guards


@pytest.mark.parametrize(("more", "first"), [
    ({**LINE, **guard("none")}, "food"), ({**LINE, **guard("escort")}, "wood"), ({**LINE, **guard("lamps")}, "wood"), ({**LINE, **guard("both")}, "wood"),
    ({**CUT, **guard("lamps")}, "food"), ({**CUT, **guard("both")}, "wood")])
def test_the_guard_of_the_line_keeps_them_off_it_unless_it_is_lamps_with_the_poles_cut(made: Catalogue, more: Mapping[Name, Value], first: str) -> None:
    assert went(after(made, {**BEND, **more}))[0] == first


def test_a_guard_that_has_used_its_turns_still_keeps_them_off(made: Catalogue) -> None:
    """All four go by the worths. The wood turns the first away, and the others pass it by."""
    assert went(after(made, {**BEND, **LINE, **guard("escort")})) == ["wood", "food", "food", "food"]


def test_a_guard_left_unpaid_is_none(made: Catalogue) -> None:
    owing = replace(holding(**FULL), unpaid=frozenset({BillId("guard_line")}))
    assert went(dawns(made, owing, 3, {**BEND, **LINE, **guard("escort")})[-1]) == ["food"]


def test_with_no_food_it_is_used_up_and_nobody_tells_of_it(made: Catalogue) -> None:
    last = after(made, BEND, charwood=900)
    assert went(last) == ["wood"] * 3 and there(last, "charwood") == 900 - 48 * 3
    assert measure(after(made, BEND, 3, charwood=900), made, facts_of(made, {**ROAD_TOWN, **BEND}))[StateId("raid_took")] is None


@pytest.mark.parametrize("camp", [CAMP, WATCH])
def test_one_of_a_period_goes_to_the_camp_and_the_town_loses_nothing(made: Catalogue, camp: Mapping[Name, Value]) -> None:
    out = dawns(made, holding(**FULL), 8, camp)
    assert len(raids_on(out)) == 4 and went(out[-1]) == ["wood"] * 3
    first = raids_on(out)[0]
    assert there(out[first], "charwood") == there(out[first], "meals") == 900


def test_the_bend_has_the_first_and_the_camp_the_second(made: Catalogue) -> None:
    out = dawns(made, holding(**FULL), 8, {**BEND, **CAMP})
    assert [went(out[n]) for n in raids_on(out)] == [["food"], ["food"], ["food", "wood"], ["food", "wood", "wood"]]


def test_each_payment_brings_both_again(made: Catalogue) -> None:
    out = dawns(made, holding(**FULL), 15, {**BEND, **CAMP}, paid=frozenset({7}))
    assert went(out[-1]) == ["food", "wood", "wood"] * 2


@pytest.mark.parametrize(("late", "places"), [(BEND, ["wood"] * 4), (CAMP, ["wood"] * 4)])
def test_one_that_starts_after_the_first_has_come_waits_for_the_next_period(made: Catalogue, late: Mapping[Name, Value], places: list[str]) -> None:
    start = after(made, {}, 3)
    assert went(dawns(made, start, 5, late)[-1]) == places


@pytest.mark.parametrize(("more", "stores"), [
    (BEND, FULL), (CAMP, FULL), ({**BEND, **CAMP}, FULL), ({**BEND, **CAMP, **BOTH}, FULL), ({**BEND, **CAMP, **LINE, **guard("both")}, FULL),
    (BEND, {"charwood": 900}), ({**BEND, **CAMP, **BOTH}, {"charwood": 900}),
    (BEND, {"meals": 20, "charwood": 5}), ({**BEND, **CAMP, **LINE, **guard("both")}, {"meals": 20, "charwood": 5})])
def test_the_next_raid_is_where_it_was_forecast(made: Catalogue, more: Mapping[Name, Value], stores: Mapping[str, int]) -> None:
    economy, seen = holding(**stores), list[str | None]()
    for n in range(15):
        said = ahead(town(economy, made, facts_of(made, {**ROAD_TOWN, **more})))
        now = dawns(made, economy, 1, more, paid=frozenset({0}) if n == 7 else frozenset())[-1]
        assert said is not None
        new = now.raids.untold[len(economy.raids.untold):]
        if now.raids.due_part.get(ROAD, 0) < economy.raids.due_part.get(ROAD, 0):
            place = "food" if said.place == "road_bend" else said.place
            told = said.place not in (None, "camp") and (said.place not in ("road_bend", "larder") or bool(said.takes))
            assert new == (((place, *next(iter(said.takes.items()), (None, 0))),) if told else ())
            assert {s: int((there(economy, s) - there(now, s)) * QUANTITY_SCALE) for s in stores} == {s: said.takes.get(StoreId(s), 0) for s in stores}
            seen.append(said.place)
        else:
            assert not new
        economy = now
    assert len(seen) == 8 and ("camp" in seen) == ((Fact.STATE, "pair_at") in more)
