"""847 and EN55: what comes once goes in whole, past the room; a load that comes again stops at it, unless it is larger than it."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Fact, Name, Value
from ashfall_app.design.ids import EffectId
from ashfall_app.design.records import Move
from ashfall_app.economy.changes import admitted
from ashfall_app.economy.cards import finish
from ashfall_app.economy.loads import brought
from ashfall_app.economy.state import CardState
from ashfall_app.economy.steps import Change, Firing, apply, town
from ashfall_app.economy.stores import cap
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from tests.economy.small import OPEN, card, small, there
from tests.economy.towns import facts_of, holding

DRIED: dict[Name, Value] = {(Fact.OPENED, "i-3"): True, (Fact.STATE, "caps_way"): "dry"}


def paid(made: Catalogue, name: str, times: int = 1, **stores: int) -> dict[str, Fraction]:
    """What the stores hold once the card's pays have each gone in so many times."""
    card_ = made.cards[CardId(name)]
    changes: list[Change] = [effect for effect, _ in card_.pays] * times
    after = apply(holding(**stores), made, facts_of(made, OPEN), tuple(changes)).economy
    return {store: there(after, store) for store in stores}


@pytest.mark.parametrize(("name", "times", "stores", "holds"), [
    ("pick_bloom", 4, {"meals": 30}, {"meals": 150}),
    ("smoke_walked", 1, {"walked_meat": 0}, {"walked_meat": 90}),
    ("walk_1", 1, {"charwood": 0}, {"charwood": 48}),
    ("hunt_melt", 2, {"meals": 36}, {"meals": 516}),
])
def test_what_comes_once_goes_in_whole(made: Catalogue, name: str, times: int, stores: dict[str, int], holds: dict[str, int]) -> None:
    assert paid(made, name, times, **stores) == holds


def test_the_caps_a_bloom_dries_all_go_in(made: Catalogue) -> None:
    economy = holding(meals=0, dried_caps=20)
    for stage in range(1, 5):
        owed = replace(economy, cards={CardId("pick_bloom"): CardState(stage=stage, owed=True)})
        economy = apply(owed, made, facts_of(made, {**OPEN, **DRIED}), (Firing(),)).economy
    assert there(economy, "dried_caps") == 140


@pytest.mark.parametrize("name", ["hunt_rut", "drive_elk"])
def test_a_load_that_comes_again_and_is_larger_than_the_room_goes_whole_while_there_is_room(made: Catalogue, name: str) -> None:
    assert paid(made, name, meals=30, hides=0) == {"meals": 150, "hides": 1}
    assert paid(made, name, 2, meals=30) == {"meals": 150}


def test_a_week_s_load_larger_than_the_room_goes_whole_while_there_is_room(made: Catalogue) -> None:
    """`r_home_stone` pays nothing until its item (economy/owners.py), so its own 100 is asked of the rule."""
    facts = facts_of(made, OPEN)
    load = made.effects[EffectId("v-5/r_home_stone")].amount
    assert isinstance(load, Fraction)
    came = [admitted(town(holding(stone=there_), made, facts), StoreId("stone"), units(int(load)), True) for there_ in (35, 36)]
    assert came == [units(100), 0]


def test_a_load_of_the_opening_that_comes_again_still_stops_at_the_room(made: Catalogue) -> None:
    nine = made.effects[EffectId("i-0/lay_to_dry/pays/0")]
    facts = facts_of(made, OPEN)
    room = cap(town(holding(dry_wood=0), made, facts), StoreId("dry_wood")) // units(1)
    after = apply(holding(dry_wood=room - 2), made, facts, (nine,)).economy
    assert there(after, "dry_wood") == room


def test_what_a_trip_is_said_to_have_brought_is_what_its_store_gained(made: Catalogue) -> None:
    trip = made.cards[CardId("deep_again")]
    facts = facts_of(made, {**OPEN, (Fact.STATE, "deep_load"): "ore"})
    room = cap(town(holding(ruddle=0), made, facts), StoreId("ruddle")) // units(1)
    after = apply(holding(ruddle=room - 10), made, facts, (trip.pays[0][0],)).economy
    assert there(after, "ruddle") == room
    assert brought.of(after.tallies, trip.id, after.time) == ((StoreId("ruddle"), units(10)),)


def test_a_scene_s_gift_goes_in_whole_once_the_piles_have_theirs() -> None:
    made = small(cards=(card("wall", {"stone": 10}),))
    step = apply(holding(stone=30), made, facts_of(made, OPEN), (Move(ALWAYS, StoreId("stone"), Fraction(50), takes=False),))
    assert (there(step.economy, "stone"), step.piled, step.moved) == (70, {StoreId("stone"): units(10)}, {StoreId("stone"): units(50)})


@pytest.mark.parametrize(("stages", "holds"), [(1, 80), (None, 36)])
def test_what_a_card_brings_goes_in_by_whether_it_comes_again(stages: int | None, holds: int) -> None:
    brings = replace(card("walk"), stages=stages, brings={StoreId("stone"): Fraction(20)})
    made = small(cards=(brings,))
    economy, done = finish(town(holding(stone=60 if stages else 30), made, facts_of(made, OPEN)), brings)
    assert (there(economy, "stone"), done.brought) == (holds, {StoreId("stone"): units(20)})
