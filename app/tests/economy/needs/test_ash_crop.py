"""Ash on the beds pays in the next Clear by how many beds got their fill (EN165, i-6/r_ash_beds_crop)."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.limits.pools import ASHED, BEDDED, POOLED, of_sown
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import SeasonTurned, apply
from ashfall_app.engine.core.units import QUANTITY_SCALE
from tests.economy.needs.test_bed_rates import ASH, days
from tests.economy.small import DAY, Played, through
from tests.economy.towns import facts_of, holding

SOWN = ("ii-1/r_warm_meals", "ii-1/r_bag_meals", *(f"ii-3/r_seed_{n}" for n in ("eight", "six", "four", "two", "rest")))
BEDS_DONE = ("beds_all", "beds_six", "beds_half", "beds_two", "beds_rest", "warm_ground")
GROWN: dict[Name, Value] = {
    **ASH, (Fact.OPENED, "ii-1"): True, (Fact.OPENED, "ii-3"): True, (Fact.STATE, "bag_way"): "sow", (Fact.STAGE, "warm_ground"): 1,
    (Fact.STATE, "beds_grown"): True,
    **{(Fact.DONE, card): True for card in BEDS_DONE}}
"""Every sown bed gives its meals, and ash goes to the beds. No pelts and no frost unless a case says so."""


def taken(handfuls: float | None, beds: int = 8) -> Economy:
    """A town whose beds have taken so many handfuls of ash since the last turn into the Clear."""
    economy = holding(meals=50, pelts=100, beds=beds)
    if handfuls is None:
        return economy
    return replace(economy, tallies={**economy.tallies, POOLED + "i-6/r_ash_beds": int(handfuls * QUANTITY_SCALE)})


def turned(economy: Economy, made: Catalogue, season: str = "clear", facts: Mapping[Name, Value] = GROWN) -> Economy:
    there = {**facts, (Fact.STATE, "season"): season}
    return apply(economy, made, facts_of(made, there), (SeasonTurned(None),)).economy


def meals(economy: Economy, made: Catalogue, facts: Mapping[Name, Value] = GROWN) -> dict[str, Fraction]:
    lines = Loop(economy, made, facts_of(made, facts)).now().table.lines
    return {str(line.source): line.want * 24 for line in lines if str(line.source) in SOWN}


def plain(made: Catalogue) -> dict[str, Fraction]:
    out = meals(taken(None), made)
    assert set(out) == set(SOWN)
    return out


def times(rates: Mapping[str, Fraction], by: Fraction) -> dict[str, Fraction]:
    return {name: n * by for name, n in rates.items()}


def test_the_rates_that_count_are_the_sown_beds_meals(made: Catalogue) -> None:
    assert of_sown(made) == {EffectId(name) for name in SOWN}


@pytest.mark.parametrize(("handfuls", "by"), [
    pytest.param(None, Fraction(1), id="never ashed"),
    pytest.param(6.25, Fraction(1), id="a bed with half its ash is none"),
    pytest.param(50, Fraction(9, 8), id="half the beds"),
    pytest.param(56.25, Fraction(9, 8), id="whole beds only"),
    pytest.param(100, Fraction(5, 4), id="all of them")])
def test_the_next_clear_counts_the_share_of_beds_that_got_their_fill(made: Catalogue, handfuls: float | None, by: Fraction) -> None:
    economy = turned(taken(handfuls), made)
    assert meals(economy, made) == times(plain(made), by)
    assert any(name.startswith((ASHED, BEDDED)) for name in economy.tallies) is (by > 1)


def test_it_multiplies_with_the_frost(made: Catalogue) -> None:
    bare: dict[Name, Value] = {**GROWN, (Fact.OPENED, "ii-6"): True, (Fact.DONE, "ash_late_beds"): False, (Fact.STATE, "beds_grown"): False}
    frosted = replace(taken(None), stores=holding(meals=50, beds=8).stores)
    ashed = replace(turned(taken(100), made), stores=frosted.stores)
    before = meals(frosted, made, bare)
    assert before["ii-3/r_seed_eight"] < plain(made)["ii-3/r_seed_eight"]
    assert meals(ashed, made, bare) == times(before, Fraction(5, 4))


def test_the_ash_the_beds_took_by_the_day_counts(made: Catalogue) -> None:
    full = days(holding(beds=8, pale_ash=0), made, ASH, 3)
    """54 handfuls: four beds full."""
    economy = turned(replace(full, stores=taken(None).stores), made)
    assert meals(economy, made) == times(plain(made), Fraction(9, 8))


@pytest.mark.parametrize("seasons", [("still",), ("still", "drift", "clear")])
def test_it_ends_with_the_clear(made: Catalogue, seasons: tuple[str, ...]) -> None:
    economy = turned(taken(100), made)
    for season in seasons:
        economy = turned(economy, made, season)
    assert meals(replace(economy, stores=taken(None).stores), made) == plain(made)


def test_a_change_of_where_the_ash_goes_keeps_what_the_beds_had(made: Catalogue) -> None:
    economy = turned(taken(100), made)
    moved: dict[Name, Value] = {**GROWN, (Fact.STATE, "ash_to"): "larder"}
    assert meals(economy, made, moved) == times(plain(made), Fraction(5, 4))
    later = days(economy, made, moved, 3)
    assert meals(replace(later, stores=taken(None).stores), made, moved) == times(plain(made), Fraction(5, 4))


def test_a_month_away_is_the_same_in_one_step_and_in_thirty(made: Catalogue) -> None:
    """One sown pair, for thirty days."""
    two: dict[Name, Value] = {**ASH, (Fact.OPENED, "ii-3"): True, (Fact.DONE, "beds_two"): True, (Fact.STATE, "beds_grown"): True}
    start = turned(replace(taken(100), stores=holding(beds=8).stores), made, facts=two)

    def month(steps: int) -> Economy:
        loop = Played(start, made, two)
        for step in range(1, steps + 1):
            through(loop, step * 30 * DAY // steps)
        return loop.economy

    once = month(1)
    assert once == month(30)
    assert meals(once, made, two) == {"ii-3/r_seed_two": Fraction(15)}
