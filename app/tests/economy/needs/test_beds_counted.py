"""A rate for each bed counts the beds of its own scope, and no other's (824)."""
from collections.abc import Mapping
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.stores import number_of
from tests.economy.towns import facts_of, holding


def counted(made: Catalogue, rate: str, facts: Mapping[Name, Value]) -> Fraction:
    town = Loop(holding(meals=50, pelts=100), made, facts_of(made, facts)).now().town
    return number_of(town, made.effects[EffectId(rate)].each)


@pytest.mark.parametrize("others", [0, 4, 8])
@pytest.mark.parametrize("stages", [1, 2])
def test_the_warm_beds_count_their_own_stages(made: Catalogue, others: int, stages: int) -> None:
    facts: dict[Name, Value] = {(Fact.STAGE, "more_beds"): others, (Fact.STAGE, "warm_ground"): stages}
    assert counted(made, "ii-1/r_warm_meals", facts) == stages


@pytest.mark.parametrize("rate", ["ii-6/r_frost_covers", "ii-6/r_frost_stones"])
@pytest.mark.parametrize(("done", "beds"), [("beds_two", 2), ("beds_half", 4), ("beds_all", 8)])
def test_the_frost_rates_count_the_late_beds(made: Catalogue, rate: str, done: str, beds: int) -> None:
    assert counted(made, rate, {(Fact.DONE, done): True, (Fact.STAGE, "more_beds"): 1}) == beds


@pytest.mark.parametrize("rate", ["i-6/r_covers_bed", "i-6/r_stones_bed"])
def test_the_first_covers_count_the_first_beds(made: Catalogue, rate: str) -> None:
    assert counted(made, rate, {(Fact.STAGE, "more_beds"): 4, (Fact.STAGE, "warm_ground"): 2, (Fact.DONE, "beds_all"): True}) == 4
