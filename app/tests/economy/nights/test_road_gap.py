"""The gap in the palisade as a place on the road's list (EN160), and the hedge that makes it worth less by the season."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import EffectId, StateId
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import Dawn, RaidsTold, SeasonTurned, apply, dawn, measure
from tests.economy.nights.road import DAY, ROAD_TOWN, dawns
from tests.economy.small import there
from tests.economy.towns import facts_of, holding

GAP: Mapping[Name, Value] = {(Fact.OPENED, "ii-7"): True, (Fact.SEEN, "F1"): True}
HEDGE: Mapping[Name, Value] = {**GAP, (Fact.DONE, "wall_hedge"): True}
WALL: Mapping[Name, Value] = {**GAP, (Fact.DONE, "wall_stone"): True}


def told(made: Catalogue, economy: Economy, more: Mapping[Name, Value]) -> list[Value]:
    """What `raid_took` says of each raid that waits, one after another."""
    facts, out = facts_of(made, {**ROAD_TOWN, **more}), list[Value]()
    while economy.raids.untold:
        now = measure(economy, made, facts)
        assert not now[StateId("gate_raided")]
        out.append(now[StateId("raid_took")])
        economy = apply(economy, made, facts, (RaidsTold(1),)).economy
    return out


def falling(made: Catalogue, by: int) -> Catalogue:
    """With so much off the hedge's worth each season."""
    name = EffectId("ii-7/r_hedge_grows")
    return replace(made, effects={**made.effects, name: replace(made.effects[name], amount=Fraction(-by))})


def turned(made: Catalogue, economy: Economy, times: int, more: Mapping[Name, Value] = HEDGE) -> Economy:
    for _ in range(times):
        economy = apply(economy, made, facts_of(made, {**ROAD_TOWN, **more}), (SeasonTurned(),)).economy
    return economy


@pytest.mark.parametrize(("charcoal", "charwood", "left"), [(900, 900, (852, 900)), (20, 900, (0, 872)), (0, 900, (0, 852)), (30, 5, (0, 0))])
def test_a_raid_through_the_gap_takes_the_charcoal_and_then_the_charwood_and_is_one_raid(
        made: Catalogue, charcoal: int, charwood: int, left: tuple[int, int]) -> None:
    last = dawns(made, holding(meals=900 if charwood > 5 else 0, charcoal=charcoal, charwood=charwood), 3, GAP)[-1]
    assert (there(last, "charcoal"), there(last, "charwood")) == left and told(made, last, GAP) == ["town"]


def test_with_the_wall_whole_nobody_comes_for_the_yard(made: Catalogue) -> None:
    last = dawns(made, holding(charcoal=900, meals=900), 8, WALL)[-1]
    assert there(last, "charcoal") == 900 and set(told(made, last, WALL)) == {"food"}


def test_neither_the_whole_roads_guards_nor_the_pins_turn_one_away_there(made: Catalogue) -> None:
    more: Mapping[Name, Value] = {**GAP, (Fact.OPENED, "iv-4"): True, (Fact.OPENED, "iii-2"): True, (Fact.DONE, "iron_pins"): True,
                                  (Fact.STATE, "he_coughs"): True, (Fact.STATE, "guard_line"): "both"}
    last = dawns(made, holding(charcoal=900, charwood=900, meals=900), 8, more)[-1]
    assert there(last, "charcoal") == 900 - 48 * 3 and told(made, last, more) == ["town"] * 3


@pytest.mark.parametrize(("turns", "meals", "place"), [(0, 900, "town"), (1, 40, "town"), (1, 41, "food"), (2, 19, "town"), (2, 20, "food")])
def test_the_hedge_makes_it_worth_less_from_the_season_after_it_was_planted(made: Catalogue, turns: int, meals: int, place: str) -> None:
    """190, 126 and 62 for a full raid, against 150 for a full one on the food."""
    less = falling(made, 64)
    start = turned(less, holding(charcoal=900, meals=meals), turns)
    assert told(less, dawns(less, start, 3, HEDGE)[-1], HEDGE) == [place]


def test_seasons_before_the_hedge_take_nothing_off(made: Catalogue) -> None:
    less = falling(made, 64)
    start = turned(less, holding(charcoal=900, meals=900), 3, GAP)
    assert told(less, dawns(less, start, 3, HEDGE)[-1], HEDGE) == ["town"]


def test_once_it_is_worth_nothing_none_comes_however_many_seasons_go_by(made: Catalogue) -> None:
    less = falling(made, 64)
    for turns in (3, 4, 9):
        last = dawns(less, turned(less, holding(charcoal=900), turns), 8, HEDGE)[-1]
        assert there(last, "charcoal") == 900 and not last.raids.untold


def test_a_turn_that_a_dawn_brings_counts_as_one_that_a_visit_does(made: Catalogue) -> None:
    """The raid of that dawn is the old season's."""
    less, facts = falling(made, 190), facts_of(made, {**ROAD_TOWN, **HEDGE})
    before = dawns(less, holding(charcoal=900), 2, HEDGE)[-1]
    after = dawn(replace(before, time=before.time + DAY), less, facts, frozenset({Dawn.SEEN_WEEK, Dawn.TURN}), 1).economy
    assert told(less, after, HEDGE) == ["town"] and len(dawns(less, after, 8, HEDGE)[-1].raids.untold) == 1
