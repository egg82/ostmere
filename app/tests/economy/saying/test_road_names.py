"""What the lines say of the road's lamps (EN73), worked from iv-7's table and v-6's line by hand."""
from dataclasses import replace
from typing import Any

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.saying.numbers import TownNumbers
from tests.economy.saying.test_oil_names import FOG
from tests.economy.towns import facts_of, holding, past

ROAD: dict[Name, Value] = {**FOG, (Fact.OPENED, "iv-7"): True, (Fact.SEEN, "north_gate"): True}
SECOND: dict[str, Any] = {f"lamps_{n}": 2 for n in (1, 2, 3)}
EVERY: dict[str, Any] = {f"lamps_{n}": 4 for n in (1, 2, 3)}


def said(made: Catalogue, name: str, oil: int = 75, low: bool = False, **states: Value) -> object:
    """`low`: the last dusk found the oil short, and the far pair are out."""
    economy = past(holding(lamp_nights=oil), "iv-5/r_oil_start")
    if low:
        economy = replace(economy, tallies={"unlit:oil_low": economy.dusk})
    told: dict[Name, Value] = {**ROAD, **{(Fact.STATE, state): value for state, value in states.items()}}
    ask = TownNumbers(economy, made, facts_of(made, told))
    return ask(Ref("game", (name,), f"game:{name}"))


@pytest.mark.parametrize(("states", "table", "stands"), [
    (SECOND, 12, 12), ({**SECOND, "low": True}, 12, 8), ({"spacing": "third", "o_cold": "carry", "lamps_1": 2, "lamps_2": 1, "lamps_3": 1}, 4, 4),
    ({"spacing": "every", "o_cold": "beacon", "low": True, **EVERY}, 8, pytest.approx(20 / 3))])
def test_the_road_burns_its_tables_amount_and_what_stands_lit(made: Catalogue, states: dict[str, Any], table: int,
                                                              stands: object) -> None:
    assert said(made, "road_burn_night", **states) == table
    assert said(made, "road_burn_as_stands", **states) == stands


@pytest.mark.parametrize(("states", "lamps"), [
    (SECOND, 6), ({"spacing": "third", "lamps_1": 2, "lamps_2": 1, "lamps_3": 1}, 4), ({"low": True, "lamps_lit": "second", **SECOND}, 6),
    (EVERY, 12)])
def test_the_lamps_before_fill_in_are_those_of_the_spacing_lit_or_not(made: Catalogue, states: dict[str, Any], lamps: int) -> None:
    assert said(made, "lamps_before_fill_in", **states) == lamps


@pytest.mark.parametrize(("dark", "lit"), [(0, 41), (3, 38)])
def test_the_causeways_lamps_are_41_less_those_dark(made: Catalogue, dark: int, lit: int) -> None:
    assert said(made, "lamps_gate_watch", causeway_dark=dark) == lit
