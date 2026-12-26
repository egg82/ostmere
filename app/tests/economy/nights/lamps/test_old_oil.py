"""The old oil left (757): jars brought home, kept as jars, ten lamp-nights in each, and burned down by the causeway and the walks
at 6 lamp-nights a night in a Still and 4 out of one. Open, the town's other lamps take 11 a night, and those two 4."""
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.nights.jars import brought
from ashfall_app.economy.plan import NIGHTFALL
from ashfall_app.economy.saying.numbers import TownNumbers
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import dawn, run, town
from ashfall_app.economy.stores import amount_in, stocked
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from tests.economy.towns import facts_of, holding

DAY = 86_400
OIL = 500


def told(jars: int, season: str = "clear", choice: str = "burn") -> dict[Name, Value]:
    return {(Fact.OPENED, "iv-5"): True, (Fact.SEEN, "fog_turn"): True, (Fact.STATE, "season"): season,
            (Fact.STATE, "night_face"): "open", (Fact.STATE, "old_oil"): choice, (Fact.STATE, "jars"): jars}


def new(made: Catalogue, jars: int) -> Economy:
    return brought(stocked(holding(lamp_nights=OIL, meals=500), made), jars)


def to(made: Catalogue, economy: Economy, facts: dict[Name, Value], time: int) -> Economy:
    while economy.time < time:
        step = run(economy, made, facts_of(made, facts), time, 1)
        assert step.economy.time > economy.time or step.stopped
        economy = step.economy
    return economy


def night(made: Catalogue, economy: Economy, facts: dict[Name, Value]) -> Economy:
    morning = (economy.time // DAY + 1) * DAY
    return dawn(to(made, economy, facts, morning), made, facts_of(made, facts), frozenset(), 1).economy


def jars_left(economy: Economy) -> Fraction:
    return Fraction(amount_in(economy, StoreId("jars")), QUANTITY_SCALE)


def oil_burned(economy: Economy) -> Fraction:
    return OIL - Fraction(amount_in(economy, StoreId("lamp_nights")), QUANTITY_SCALE)


def said(made: Catalogue, economy: Economy, facts: dict[Name, Value]) -> object:
    return TownNumbers(economy, made, facts_of(made, facts))(Ref("game", ("old_oil",), "game:old_oil"))


def gone(made: Catalogue, economy: Economy, facts: dict[Name, Value]) -> bool:
    return bool(town(economy, made, facts_of(made, facts)).facts.value((Fact.STATE, "old_oil_gone")))


def test_with_no_jar_brought_nothing_is_counted_or_gone(made: Catalogue) -> None:
    economy = night(made, new(made, 0), told(0))
    assert StoreId("jars") not in economy.stores
    assert (said(made, economy, told(0)), gone(made, economy, told(0)), oil_burned(economy)) == (0, False, 15)


def test_one_jar_is_two_nights_and_half_of_a_third(made: Catalogue) -> None:
    economy, facts = new(made, 1), told(1)
    seen: list[tuple[object, bool, Fraction]] = []
    for _ in range(4):
        economy = night(made, economy, facts)
        seen.append((said(made, economy, facts), gone(made, economy, facts), oil_burned(economy)))
    assert seen == [(6, False, 11), (2, False, 22), (0, True, 35), (0, True, 50)]


def test_jars_that_are_kept_stand_in_the_shed(made: Catalogue) -> None:
    economy = night(made, new(made, 24), told(24, choice="keep"))
    assert (jars_left(economy), oil_burned(economy)) == (24, 15)


def test_the_season_turns_while_they_burn(made: Catalogue) -> None:
    economy = night(made, new(made, 24), told(24, "still"))
    assert said(made, economy, told(24, "still")) == 234
    economy = night(made, economy, told(24, "clear"))
    assert said(made, economy, told(24)) == 230 and jars_left(economy) == 23


@pytest.mark.parametrize("jars", [1, 8])
def test_one_step_burns_what_many_do(made: Catalogue, jars: int) -> None:
    facts = told(jars)
    whole = to(made, new(made, jars), facts, DAY)
    cut = new(made, jars)
    for time in range(NIGHTFALL // 7, DAY + 1, NIGHTFALL // 7):
        cut = to(made, cut, facts, min(time, DAY))
    cut = to(made, cut, facts, DAY)
    assert [cut.stores[StoreId(s)] for s in ("jars", "lamp_nights")] == [whole.stores[StoreId(s)] for s in ("jars", "lamp_nights")]


def test_a_jar_brought_after_the_last_is_burned_is_there_to_burn(made: Catalogue) -> None:
    economy = new(made, 1)
    for _ in range(3):
        economy = night(made, economy, told(1))
    economy = brought(economy, 2)
    assert (jars_left(economy), gone(made, economy, told(2))) == (1, False)
    assert brought(economy, 2) is economy
