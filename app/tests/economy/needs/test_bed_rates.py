"""What the beds take of the pale ash (i-6/r_ash_beds), and what the frost takes of the new beds (ii-6/r_frost_beds)."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import SeasonTurned, apply, dawn, run
from ashfall_app.engine.core.ids import CardId
from tests.economy.small import DAY, there
from tests.economy.towns import facts_of, holding, past

ASH: dict[Name, Value] = {(Fact.OPENED, "i-6"): True, (Fact.OPENED, "ii-4"): True, (Fact.OPENED, "ii-6"): True, (Fact.STATE, "flux_way"): "hand",
                          (Fact.STATE, "player_is"): "town", (Fact.STATE, "season"): "clear", (Fact.STATE, "ash_to"): "beds"}
"""Ash comes by the day, 18 of it, and goes to the beds."""


def days(economy: Economy, made: Catalogue, facts: Mapping[Name, Value], n: int) -> Economy:
    for _ in range(n):
        end = economy.time // DAY * DAY + DAY
        while economy.time < end:
            economy = run(economy, made, facts_of(made, facts), end, 1).economy
        economy = dawn(economy, made, facts_of(made, facts), frozenset(), 1).economy
    return economy


def ash(economy: Economy, made: Catalogue, facts: Mapping[Name, Value], n: int) -> Fraction:
    return there(days(economy, made, facts, n), "pale_ash")


@pytest.mark.parametrize(("beds", "stored", "n", "left"), [
    pytest.param(8, 10, 5, 10, id="all that comes, and none of what was stored"),
    pytest.param(8, 10, 6, 18, id="past 100 for eight beds it piles up"),
    pytest.param(4, 0, 3, 4, id="past 50 for four"),
    pytest.param(8, 40, 3, 40, id="a full store keeps what it has"),
    pytest.param(8, 50, 3, 50, id="and so does one over its cap")])
def test_the_beds_take_the_new_ash_up_to_their_fill(made: Catalogue, beds: int, stored: int, n: int, left: int) -> None:
    assert ash(holding(beds=beds, pale_ash=stored), made, ASH, n) == left


def test_a_full_store_loses_none_of_what_the_beds_are_to_have(made: Catalogue) -> None:
    economy = days(holding(beds=4, pale_ash=40), made, ASH, 2)
    assert ash(replace(economy, stores=holding(time=2 * DAY, pale_ash=0, beds=4).stores), made, ASH, 1) == 4


def test_the_beds_take_none_where_the_ash_goes_elsewhere(made: Catalogue) -> None:
    facts = {**ASH, (Fact.STATE, "ash_to"): "larder"}
    assert ash(past(holding(beds=8, pale_ash=10), "i-6/r_ash_larder"), made, facts, 1) == 28


@pytest.mark.parametrize(("season", "left"), [("clear", 0), ("still", 18)])
def test_the_count_begins_again_at_the_next_clear(made: Catalogue, season: str, left: int) -> None:
    full = days(holding(beds=4, pale_ash=0), made, ASH, 3)
    facts = {**ASH, (Fact.STATE, "season"): season}
    turned = apply(replace(full, stores=holding(beds=4, pale_ash=0).stores), made, facts_of(made, facts), (SeasonTurned(None),)).economy
    assert ash(turned, made, facts, 1) == left


FROST: dict[Name, Value] = {(Fact.OPENED, "ii-3"): True, (Fact.OPENED, "ii-6"): True, (Fact.OPENED, "iii-6"): True,
                            (Fact.DONE, "beds_all"): True, (Fact.STATE, "season"): "clear", (Fact.STAGE, "kin_beds"): 1}
"""Eight new beds under covers, and a bed that isn't one of them."""


@pytest.mark.parametrize(("beds", "grown", "n", "left"), [
    pytest.param(8, False, 4, 22, id="the four sown late aren't counted"),
    pytest.param(8, True, 4, 0, id="from the flag every bed is"),
    pytest.param(12, True, 9, 12, id="and one sown after it")])
def test_beds_sown_since_the_last_clear_take_none_until_they_have_grown(made: Catalogue, beds: int, grown: bool, n: int, left: int) -> None:
    facts: dict[Name, Value] = {**ASH, (Fact.DONE, "beds_half"): True, (Fact.STATE, "beds_grown"): grown}
    assert ash(holding(beds=beds, pale_ash=0), made, facts, n) == left


@pytest.mark.parametrize("grown", [False, True])
def test_the_card_for_the_late_beds_ash_goes_as_they_have_grown(made: Catalogue, grown: bool) -> None:
    facts: dict[Name, Value] = {**ASH, (Fact.DONE, "beds_half"): True, (Fact.SEEN, "larder_after"): True, (Fact.STATE, "beds_grown"): grown}
    assert facts_of(made, facts).holds(made.cards[CardId("ash_late_beds")].when) is not grown


@pytest.mark.parametrize("turned", [False, True])
def test_the_larder_takes_a_hundred_of_the_new_ash_in_all(made: Catalogue, turned: bool) -> None:
    facts: dict[Name, Value] = {**ASH, (Fact.STATE, "ash_to"): "larder"}
    economy = days(holding(pale_ash=10), made, facts, 3)
    assert there(economy, "pale_ash") == 10
    if turned:
        economy = apply(economy, made, facts_of(made, facts), (SeasonTurned(None),)).economy
    assert ash(economy, made, facts, 3) == 10 + 6 * 18 - 100


def meals(made: Catalogue, facts: Mapping[Name, Value], pelts: int) -> dict[str, Fraction]:
    lines = Loop(holding(meals=50, pelts=pelts), made, facts_of(made, facts)).now().table.lines
    return {str(line.source): line.want * 24 for line in lines if line.store == "meals" and line.want > 0}


def test_the_frost_takes_three_in_ten_of_what_the_new_beds_make(made: Catalogue) -> None:
    covered, bare = meals(made, FROST, 100), meals(made, FROST, 0)
    assert covered["ii-3/r_seed_eight"] == 48 and len(covered) > 1
    assert bare == covered | {"ii-3/r_seed_eight": Fraction(336, 10)}


@pytest.mark.parametrize("unless", [
    {(Fact.STATE, "season"): "still"}, {(Fact.DONE, "ash_late_beds"): True}, {(Fact.STATE, "frost_way"): "stones"}])
def test_the_frost_takes_nothing_while_its_condition_doesnt_hold(made: Catalogue, unless: dict[Name, Value]) -> None:
    assert meals(made, {**FROST, **unless}, 0)["ii-3/r_seed_eight"] == 48
