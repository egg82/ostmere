"""SC40: beside a time past the look, the rate is that look's average, so that the two never point opposite ways."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import Do, On, Per
from tests.economy.small import DAY, HOUR, rate
from tests.game.ahead.test_paced import FAT, STRIPS, paced, stored
from tests.game.joined import start


def sawtooth(drip: int, stroke: int) -> Catalogue:
    """Fat goes `drip` an hour all day, and `stroke` of it comes or goes at one stroke each night."""
    made = stored(1000)
    more = (rate("drip", On.STORE, "fat", Fraction(drip, 10)), rate("stroke", On.STORE, "fat", stroke, Per.NIGHT, Do.ADD))
    return replace(made, effects={**made.effects, **{e.id: e for e in more}})


def test_a_store_that_falls_all_day_and_fills_at_a_stroke_has_the_days_average() -> None:
    made = sawtooth(-1, 6)
    got = paced(start(made, fat=40), made, DAY)
    assert got.rates[FAT] == Fraction(-1, 10) and got.fills[FAT] > got.until
    assert got.averages[FAT] > 0
    assert got.fills[FAT] - got.until <= (1000 - 40) / got.averages[FAT] * HOUR


def test_one_that_rises_all_day_and_is_emptied_at_a_stroke_has_it_too() -> None:
    made = sawtooth(1, -6)
    got = paced(start(made, fat=400), made, DAY)
    assert got.rates[FAT] > 0 and got.empties[FAT] > got.until and got.averages[FAT] < 0


def test_within_the_look_there_is_no_average() -> None:
    made = stored(10)
    got = paced(start(made, fat=4, strips=8), made, DAY)
    assert (got.fills[FAT], got.empties[STRIPS]) == (6 * HOUR, 8 * HOUR) and dict(got.averages) == {}
