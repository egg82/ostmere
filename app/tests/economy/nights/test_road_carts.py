"""What a raid takes from a cart, and what the guards of the whole road turn away (EN144, EN67)."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import EffectId, StateId
from ashfall_app.economy.orders import CartsSized
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import apply, measure, town
from ashfall_app.economy.nights.road import ahead
from tests.economy.nights.road import ROAD_TOWN, dawns, raids_on
from tests.economy.nights.test_road_where import went
from tests.economy.small import there
from tests.economy.towns import facts_of, holding

SIZED: Mapping[Name, Value] = {(Fact.OPENED, "ii-6"): True, (Fact.SEEN, "Y8"): True}
WOOD_ONLY = {**SIZED, (Fact.STATE, "larder_kind"): "iron", (Fact.DONE, "latches"): True}
EVERY_LEG: Mapping[Name, Value] = {(Fact.OPENED, "iv-1"): True, (Fact.OPENED, "iv-4"): True, (Fact.STATE, "he_coughs"): True}


def sized(made: Catalogue, economy: Economy, small: bool) -> Economy:
    return apply(economy, made, facts_of(made, ROAD_TOWN), (CartsSized(small),)).economy


@pytest.mark.parametrize(("small", "charwood", "left"), [(False, 900, 852), (False, 60, 30), (False, 1, 1), (True, 900, 852), (True, 60, 12)])
def test_a_raid_takes_half_of_a_big_cart_and_all_of_a_small_one(made: Catalogue, small: bool, charwood: int, left: int) -> None:
    """Never more than a band can carry, which is 48."""
    start = sized(made, holding(charwood=charwood), small)
    assert there(dawns(made, start, 3, WOOD_ONLY)[-1], "charwood") == left


CARTS: Mapping[Name, Value] = {**WOOD_ONLY, (Fact.OPENED, "ii-4"): True, (Fact.SEEN, "post_stands"): True}
FLEET: Mapping[Name, Value] = {**CARTS, (Fact.OPENED, "iii-9"): True, (Fact.STATE, "cart_way"): "cut", (Fact.STATE, "great_cart"): True}


@pytest.mark.parametrize("more", [CARTS, FLEET])
@pytest.mark.parametrize(("small", "charwood", "left"), [(False, 900, 885), (False, 20, 10), (True, 900, 880), (True, 12, 0)])
def test_a_cart_is_as_full_as_it_holds_or_as_its_store_was_and_no_fleet_makes_a_raid_bigger(
        made: Catalogue, more: Mapping[Name, Value], small: bool, charwood: int, left: int) -> None:
    """With a big cart of 30 loads, half of which one raid takes, and a small one of 20, which goes whole."""
    holds = {EffectId(name): Fraction(n) for name, n in (("ii-4/r_cart_holds", 30), ("ii-6/r_cart_less", 20))}
    lesser = replace(made, effects={**made.effects, **{e: replace(made.effects[e], amount=n) for e, n in holds.items()}})
    assert there(dawns(lesser, sized(lesser, holding(charwood=charwood), small), 3, more)[-1], "charwood") == left


def test_the_lines_page_sets_the_carts_and_big_ones_run_until_it_does(made: Catalogue) -> None:
    def size(economy: Economy) -> Value:
        return measure(economy, made, facts_of(made, ROAD_TOWN))[StateId("cart_size")]
    small = sized(made, holding(), True)
    assert (size(holding()), size(small), size(sized(made, small, False))) == ("big", "small", "big")


def test_a_cart_is_lost_once_one_is_robbed_after_he_is_carried_up(made: Catalogue) -> None:
    def lost(more: Mapping[Name, Value]) -> Value:
        return measure(dawns(made, holding(charwood=900), 3, more)[-1], made, facts_of(made, ROAD_TOWN))[StateId("cart_lost")]
    up: Mapping[Name, Value] = {(Fact.SEEN, "carried_up"): True}
    guarded: Mapping[Name, Value] = {**up, (Fact.STATE, "guard_wood"): "escort"}
    assert [lost(more) for more in ({}, guarded, up)] == [False, False, True]


@pytest.mark.parametrize(("guard", "poles_cut", "places", "charwood"), [
    ("none", False, ["wood"] * 3, 756), ("escort", False, ["wood", "food", "food"], 900), ("both", False, ["wood", "food"], 900),
    ("lamps", True, ["wood"] * 3, 756), ("both", True, ["wood", "food", "food"], 900)])
def test_the_lines_guards_turn_away_one_or_two_and_with_no_poles_the_lamps_none(
        made: Catalogue, guard: str, poles_cut: bool, places: list[str], charwood: int) -> None:
    more = {**EVERY_LEG, (Fact.STATE, "guard_line"): guard, (Fact.SEEN, "poles_cut"): poles_cut}
    last = dawns(made, holding(meals=900, charwood=900), 8, more)[-1]
    assert [place for place in went(last) if place != "larder"] == places and there(last, "charwood") == charwood


def test_they_have_their_turn_again_after_a_payment_and_the_page_says_so(made: Catalogue) -> None:
    more = {**EVERY_LEG, (Fact.STATE, "guard_line"): "escort"}
    out = dawns(made, holding(meals=900, charwood=900), 15, more, paid=frozenset({7}))
    assert went(out[-1]) == ["wood", "food", "food"] * 2
    said = [ahead(town(e, made, facts_of(made, {**ROAD_TOWN, **more}))) for e in (holding(charwood=900), out[3])]
    assert [bool(a and a.takes) for a in said] == [False, True]


def test_one_off_the_flats_counts_only_once_raids_are_for_every_leg(made: Catalogue) -> None:
    off: Mapping[Name, Value] = {(Fact.OPENED, "iv-1"): True, (Fact.STATE, "stone_end"): True, (Fact.STATE, "pile_way"): "guard"}
    start = holding(meals=900, charwood=900)
    before, after, whole = (len(raids_on(dawns(made, replace(start), 8, more))) for more in (off, {**EVERY_LEG, **off}, EVERY_LEG))
    assert (before, after, whole) == (4, 2, 3)
