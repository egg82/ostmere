"""The rates that count the road's lamps besides its oil: loads, the spirit's bowls and the player's share, against the sheets' amounts."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.stores import acts, amounts, number_of
from tests.economy.towns import facts_of, holding

BOUND: dict[Name, Value] = {(Fact.OPENED, "iv-7"): True, (Fact.OPENED, "v-1"): True, (Fact.DONE, "first_pour"): True, (Fact.SEEN, "north_gate"): True, (Fact.STATE, "o_cold"): "beacon",
                            (Fact.STATE, "road_oil"): "spirit", (Fact.STATE, "ration"): "full",
                            **{(Fact.STATE, f"lamps_{n}"): 4 for n in (1, 2, 3)}}


def moved(made: Catalogue, rate: str, facts: dict[Name, Value], dark: bool = False) -> float:
    """What it comes to a time: the items of its store, or the percent of the player."""
    economy = holding()
    if dark:   # The far pair go out on `oil_low`, which the town reads from the last dusk.
        economy = replace(economy, tallies={"unlit:oil_low": economy.dusk})
    town = Loop(economy, made, facts_of(made, facts)).now().town
    effect = made.effects[EffectId(rate)]
    if not acts(town, effect):
        return 0
    if found := amounts(town, effect):
        return float(found[0][1])
    assert isinstance(effect.amount, Fraction)
    return float(number_of(town, effect.each) * effect.amount)


@pytest.mark.parametrize(("rate", "lit", "dark"), [
    ("iv-7/r_load_oil", -12, -10), ("v-1/r_spirit_food", -24, -20), ("iv-7/r_beacon_share", 48, 40)])
def test_a_rate_counts_twelve_lamps_and_ten_with_the_far_pair_dark(made: Catalogue, rate: str, lit: int, dark: int) -> None:
    assert moved(made, rate, BOUND) == lit
    assert moved(made, rate, BOUND, dark=True) == dark
    assert moved(made, rate, {}) == 0, "a town with none of it"
