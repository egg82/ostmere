"""Where a raid on the road goes, and what turns it away (EN67, EN140 to EN142)."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import SeasonTurned, VisitBegan, apply
from tests.economy.nights.road import CLEAR, ROAD_TOWN, STILL, dawns
from tests.economy.towns import facts_of, holding

FOOD: Mapping[Name, Value] = {(Fact.STATE, "guard_food"): "escort", (Fact.STATE, "guard_wood"): "none"}
WOOD: Mapping[Name, Value] = {(Fact.STATE, "guard_food"): "none", (Fact.STATE, "guard_wood"): "escort"}
BOTH: Mapping[Name, Value] = {(Fact.STATE, "guard_food"): "dust", (Fact.STATE, "guard_wood"): "escort"}
BURNED: Mapping[Name, Value] = {(Fact.STATE, "larder_burned"): True}

SAFE: Mapping[Name, Value] = {(Fact.OPENED, "ii-6"): True, (Fact.STATE, "larder_kind"): "iron", (Fact.DONE, "latches"): True}


def went(economy: Economy) -> list[str]:
    return [str(place) for place, _, _ in economy.raids.untold]


@pytest.mark.parametrize(("season", "meals", "charwood", "place"), [
    ({}, 900, 900, "wood"), (CLEAR, 900, 900, "wood"), (STILL, 900, 900, "food"),
    ({}, 900, 44, "food"), ({}, 900, 45, "food"), ({}, 900, 46, "wood"), ({}, 0, 1, "wood"), ({}, 1, 0, "food")])
def test_it_goes_where_worth_times_what_is_there_of_a_full_raid_comes_highest(
        made: Catalogue, season: Mapping[Name, Value], meals: int, charwood: int, place: str) -> None:
    """In a Drift 45 of 48 loads of wood are worth 150, as a full raid on the food is: a tie, which the list's order settles."""
    assert went(dawns(made, holding(meals=meals, charwood=charwood), 5, season)[-1])[:1] == [place]


def test_where_nothing_is_there_to_take_none_is_told_of(made: Catalogue) -> None:
    assert went(dawns(made, holding(), 8)[-1]) == []


@pytest.mark.parametrize(("guards", "places"), [
    ({}, ["wood"] * 4), (FOOD, ["wood"] * 4), (WOOD, ["wood", "food", "food", "food"]), (BOTH, ["wood", "food", "larder", "larder"]),
    ({**BOTH, **BURNED}, ["wood", "food", "larder", "larder"]),
    ({**BOTH, **BURNED, **SAFE}, ["wood", "food"])])
def test_a_guarded_place_turns_one_away_and_the_others_pass_it_by(made: Catalogue, guards: Mapping[Name, Value], places: list[str]) -> None:
    assert went(dawns(made, holding(meals=900, charwood=900), 8, guards)[-1]) == places


def test_a_guard_moved_before_a_raid_keeps_its_turn(made: Catalogue) -> None:
    before = dawns(made, holding(meals=900, charwood=900), 2, FOOD)[-1]
    after = dawns(made, before, 6, WOOD)[-1]
    assert went(after) == ["wood", "food", "food", "food"] and after.raids.spent_guards == {"guard_wood"}


def test_one_moved_after_a_raid_guards_in_name_only(made: Catalogue) -> None:
    used = dawns(made, holding(meals=900, charwood=900), 3, WOOD)[-1]
    moved = dawns(made, used, 2, FOOD)[-1]
    assert went(moved) == ["wood", "wood"]
    bare_of_wood = dawns(made, replace(moved, stores=holding(meals=900).stores), 3, FOOD)[-1]
    assert went(bare_of_wood) == ["wood", "wood", "food", "food"] and not bare_of_wood.raids.spent_guards


def test_a_second_guard_has_its_own_turn_though_the_first_has_used_its(made: Catalogue) -> None:
    used = dawns(made, holding(meals=900, charwood=900), 3, WOOD)[-1]
    assert dawns(made, used, 2, BOTH)[-1].raids.spent_guards == {"guard_wood", "guard_food"}


def test_a_guard_paid_for_again_turns_one_away_again(made: Catalogue) -> None:
    """The first of four takes its turn, the next three pass it by, and so it goes in the period after the payment."""
    out = dawns(made, holding(meals=900, charwood=900), 15, WOOD, paid=frozenset({7, 14}))
    assert went(out[-1]) == ["wood", "food", "food", "food"] * 2
    assert went(dawns(made, holding(meals=900, charwood=900), 15, WOOD)[-1]) == ["wood", *["food"] * 7]


def test_a_raid_on_the_last_night_of_a_period_meets_the_guard_of_that_period(made: Catalogue) -> None:
    out = dawns(made, holding(meals=900, charwood=900), 8, WOOD, paid=frozenset({7}))
    assert went(out[-1])[-1] == "food" and not out[-1].raids.spent_guards


def test_one_not_paid_for_again_lapses(made: Catalogue) -> None:
    """The bill has put it at `none` by the next dawn."""
    paid = dawns(made, holding(meals=900, charwood=900), 8, WOOD, paid=frozenset({7}))[-1]
    assert went(dawns(made, paid, 7)[-1])[4:] == ["wood"] * 4 and went(dawns(made, paid, 7, WOOD)[-1])[4:] == ["wood", "food", "food", "food"]


def test_a_bill_that_waits_for_its_scene_leaves_the_guards_as_they_are(made: Catalogue) -> None:
    used = dawns(made, holding(meals=900, charwood=900), 3, WOOD)[-1]
    held = replace(used, tallies={**used.tallies, "bill:held:first": 1})
    assert dawns(made, held, 1, WOOD, paid=frozenset({0}))[-1].raids.spent_guards == {"guard_wood"}
    visit = apply(held, made, facts_of(made, {**ROAD_TOWN, **WOOD}), (VisitBegan(),)).economy
    assert not visit.raids.spent_guards


def test_the_turn_of_a_season_gives_each_guard_its_turn_again(made: Catalogue) -> None:
    used = dawns(made, holding(meals=900, charwood=900), 3, WOOD)[-1]
    turned = apply(used, made, facts_of(made, {**ROAD_TOWN, **WOOD}), (SeasonTurned(),)).economy
    assert used.raids.spent_guards and not turned.raids.spent_guards and turned.raids.due_part == used.raids.due_part
