"""A bed makes meals from the fourth day after it was sown (823)."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.stores import acts, amount_in, amounts
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from tests.economy.small import HOUR, begun
from tests.economy.towns import facts_of, holding

SEEDS = {"ii-3/r_seed_eight": ("beds_all", 48), "ii-3/r_seed_six": ("beds_six", 36), "ii-3/r_seed_four": ("beds_half", 24),
         "ii-3/r_seed_two": ("beds_two", 12), "ii-3/r_seed_rest": ("beds_rest", 24)}


def meals(made: Catalogue, rate: str, facts: Mapping[Name, Value]) -> Fraction:
    open_too: Mapping[Name, Value] = {**facts, (Fact.OPENED, rate.partition("/")[0]): True}
    town = Loop(holding(meals=50), made, facts_of(made, open_too)).now().town
    effect = made.effects[EffectId(rate)]
    return sum((n for store, n in amounts(town, effect) if store == StoreId("meals")), Fraction()) if acts(town, effect) else Fraction()


@pytest.mark.parametrize(("days", "wanted"), [((3,), 0), ((4,), 12), ((4, 3), 12), ((3, 3), 0), ((5, 4), 24), ((None,), 12), ((None, None), 24),
                                              ((None, 0), 12)])
def test_each_stage_of_warm_ground_waits_from_its_own(made: Catalogue, days: tuple[int | None, ...], wanted: int) -> None:
    facts: dict[Name, Value] = {(Fact.STAGE, "warm_ground"): len(days)}
    facts |= {(Fact.DAYS, f"warm_ground@{n}"): d for n, d in enumerate(days, 1)}
    assert meals(made, "ii-1/r_warm_meals", facts) == wanted


@pytest.mark.parametrize(("days", "wanted"), [(3, 0), (4, 12), (None, 12)])
def test_the_third_bag_waits_from_the_last_stage(made: Catalogue, days: int | None, wanted: int) -> None:
    facts: dict[Name, Value] = {(Fact.DONE, "warm_ground"): True, (Fact.STATE, "bag_way"): "sow", (Fact.DAYS, "warm_ground"): days}
    assert meals(made, "ii-1/r_bag_meals", facts) == wanted


@pytest.mark.parametrize("rate", SEEDS)
def test_the_sown_beds_wait_four_days(made: Catalogue, rate: str) -> None:
    card, wanted = SEEDS[rate]
    for days, got in ((3, 0), (4, wanted), (None, wanted)):
        assert meals(made, rate, {(Fact.DONE, card): True, (Fact.DAYS, card): days}) == got, days


@pytest.mark.parametrize(("facts", "beds"), [({}, 0), ({(Fact.STATE, "bag_way"): "sow"}, 2)])
def test_the_third_bag_sows_two_beds_once_the_ground_is_warm(made: Catalogue, facts: dict[Name, Value], beds: int) -> None:
    told: Mapping[Name, Value] = {**facts, (Fact.OPENED, "ii-1"): True, (Fact.DONE, "warm_ground"): True}
    one = made.effects[EffectId("ii-1/r_bag_beds")]
    loop = begun(holding(), replace(made, effects={one.id: one}, cards={}, people={}), told)
    assert loop.run(HOUR) is None
    assert amount_in(loop.economy, StoreId("beds")) == units(beds)


def test_the_save_keeps_the_day_of_each_stage_that_a_wait_counts_from(made: Catalogue) -> None:
    assert made.dated[CardId("warm_ground")] >= {1, 2}
