"""What the lamps' oil is read for at dusk (EN126, EN129, as answers 110, 127 and 316 have them): against the whole of tonight's need,
the town's lamps before the road's, and what goes dark stays dark that night."""
from collections.abc import Mapping
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Condition, Fact, Name, Not, Value
from ashfall_app.design.effects import CardTarget, Do, Effect, On, Per
from ashfall_app.design.records import Move
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import apply, dawn
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.small import OPEN, begun, counted, rate, small, went
from tests.economy.towns import facts_of, holding, past

ROAD = "iv-7/r_road_plain_oil"
STATES = ("oil_out", "oil_low")


def lamps(name: str, amount: int, when: Condition = ALWAYS) -> Effect:
    return rate(name, On.NEED, "lamp_nights", amount, Per.NIGHT, when=when)


def unless(state: str) -> Condition:
    return Not(Atom(Fact.STATE, state))


TOWN = small(lamps("hall", 3), lamps("walks", 1, unless("oil_out")), lamps(ROAD, 4), counts=STATES)
"""Four for the town and four for the road."""


def dark(loop: Loop) -> set[str]:
    return {name for name in STATES if counted(loop, name)}


def lit(loop: Loop) -> dict[str, Fraction]:
    return {str(x.source): -x.gets for x in loop.now().table.lines if x.store == "lamp_nights" and x.gets < 0}


@pytest.mark.parametrize(("oil", "says"), [(8, set[str]()), (7, {"oil_low"}), (4, {"oil_low"}), (3, {*STATES})])
def test_the_road_goes_dark_before_the_town(oil: int, says: set[str]) -> None:
    loop = begun(holding(lamp_nights=oil), TOWN)
    assert dark(went(loop, Fraction(119, 10))) == set()
    assert dark(went(loop, Fraction(1, 10))) == says
    assert ("walks" in lit(loop)) is ("oil_out" not in says)


def given(economy: Economy, made: Catalogue, facts: Mapping[Name, Value], oil: int) -> Economy:
    return apply(economy, made, facts_of(made, facts), (Move(ALWAYS, StoreId("lamp_nights"), Fraction(oil), False),)).economy


def test_what_goes_dark_stays_dark_that_night() -> None:
    loop = went(begun(holding(lamp_nights=3), TOWN), 19)
    loop = begun(given(loop.economy, TOWN, OPEN, 30), TOWN)
    assert dark(went(loop, 4)) == {*STATES} and "walks" not in lit(loop)
    next_day = dawn(went(loop, 1).economy, TOWN, facts_of(TOWN, OPEN), frozenset(), 1).economy
    assert dark(went(begun(next_day, TOWN), 12)) == set()


def test_the_lamps_that_are_dark_count_in_what_the_next_night_needs() -> None:
    """Enough for the hall alone is not enough. The road waits for three nights of its own."""
    for oil, says in ((3, {*STATES}), (4, {"oil_low"}), (11, {"oil_low"}), (12, set[str]())):
        loop = went(begun(holding(lamp_nights=0), TOWN), 24)
        assert dark(loop) == {*STATES}
        next_day = dawn(loop.economy, TOWN, facts_of(TOWN, OPEN), frozenset(), 1).economy
        assert dark(went(begun(given(next_day, TOWN, OPEN, oil), TOWN), 12)) == says


def test_the_town_is_fed_before_the_road() -> None:
    """An equal share for each of the town's, and the road has what they leave."""
    made = small(lamps("hall", 12), lamps("mine", 12), lamps(ROAD, 12), rate("spill", On.NEED, "lamp_nights", 2),
                 rate("eels", On.STORE, "lamp_nights", 2))
    assert lit(went(begun(holding(lamp_nights=0), made), 13)) == dict.fromkeys(("hall", "mine", "spill"), Fraction(2, 3))


BED = (CardTarget(CardId("bed_lamp")),)


@pytest.mark.parametrize(("oil", "says"), [(2, set[str]()), (1, {"oil_out"})])
def test_a_lamp_bedded_in_cauk_burns_a_third_at_dusk(oil: int, says: set[str]) -> None:
    """after-the-ending/r_bed_oil, on a need of six that says the lamp is bedded."""
    made = small(rate("lamp", On.NEED, "lamp_nights", 6, Per.NIGHT, within=BED),
                 rate("bedded", On.NEED, "lamp_nights", "1/3", Per.NIGHT, Do.TIMES, within=BED), counts=STATES)
    assert dark(went(begun(holding(lamp_nights=oil), made), 12)) & {"oil_out"} == says


FOG: dict[Name, Value] = {(Fact.OPENED, "iv-5"): True, (Fact.SEEN, "fog_turn"): True, (Fact.STATE, "night_face"): "open",
                          (Fact.STATE, "o_kitchen"): "stewpot", (Fact.STATE, "season"): "clear"}
NORTH: dict[Name, Value] = {**FOG, (Fact.OPENED, "iv-7"): True, (Fact.STATE, "o_cold"): "lodge", (Fact.STATE, "lodge_mix"): "plain",
                            (Fact.STATE, "lamps_plain"): 2}


@pytest.mark.parametrize(("facts", "oil", "says"), [
    (FOG, 15, set[str]()), (FOG, 14, {"oil_out"}),
    (NORTH, 19, set[str]()), (NORTH, 18, {"oil_low"}), (NORTH, 15, {"oil_low"}), (NORTH, 14, {*STATES})])
def test_the_real_lamps_are_read_at_dusk(made: Catalogue, facts: Mapping[Name, Value], oil: int, says: set[str]) -> None:
    loop = went(begun(past(holding(lamp_nights=oil), "iv-5/r_oil_start"), made, facts), 12)
    assert dark(loop) == says
    lamps_out = {"iv-5/r_oil_walks", "iv-5/r_oil_watch"}
    assert lamps_out & lit(loop).keys() == (set() if "oil_out" in says else lamps_out)
    midnight = begun(given(went(loop, 7).economy, made, facts, 20), made, facts)
    assert dark(midnight) == says and (lamps_out & lit(midnight).keys() == set()) is ("oil_out" in says)
