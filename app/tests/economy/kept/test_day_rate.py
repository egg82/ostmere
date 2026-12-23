"""Ruling 467: whether a store goes down, and for how long it lasts, go by a whole day's rate, dark hours included."""
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Value
from ashfall_app.design.effects import Effect, On, Per
from ashfall_app.design.saying.sums import NeverOut
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.saying.numbers import TownNumbers
from tests.economy.small import HOUR, OPEN, Played, begun, counted, line, rate, small
from tests.economy.towns import facts_of, holding

HOURS_OF_DAY = (0, 6, 11, 12, 18, 23, 30)
"""The dusk of a day is at its twelfth hour."""


def town(*effects: Effect) -> Catalogue:
    return small(*effects, counts=("stores_hold",))


def burnt(by_night: int) -> Effect:
    return rate("lamps", On.NEED, "meals", by_night, Per.NIGHT)


def grown(a_day: int) -> Effect:
    return rate("grow", On.STORE, "meals", a_day, Per.DAY)


def holds(made: Catalogue, hour: int, meals: int = 30) -> Value:
    return counted(Played(holding(hour * HOUR, meals=meals), made, OPEN), "stores_hold")


def days(made: Catalogue, hour: int, meals: int = 30, kind: str = "lasts") -> Fraction | None:
    """None where the store isn't going down."""
    ask = TownNumbers(holding(hour * HOUR, meals=meals), made, facts_of(made, OPEN))
    try:
        got = ask(Ref(kind, ("meals",), f"{kind}:meals"))
    except NeverOut:
        return None
    assert isinstance(got, Fraction)
    return got


def test_a_store_that_falls_at_night_and_rises_more_by_day_never_runs_out() -> None:
    made = town(grown(24), burnt(18))
    assert [holds(made, h) for h in HOURS_OF_DAY] == [True] * len(HOURS_OF_DAY)
    assert [days(made, h) for h in HOURS_OF_DAY] == [None] * len(HOURS_OF_DAY)


def test_a_store_that_rises_by_day_and_falls_over_the_day_runs_out() -> None:
    made = town(grown(24), burnt(36))
    assert [holds(made, h) for h in HOURS_OF_DAY] == [False] * len(HOURS_OF_DAY)
    assert [days(made, h) for h in HOURS_OF_DAY] == [Fraction(30, 12)] * len(HOURS_OF_DAY)


def test_a_count_by_what_is_there_takes_a_whole_days_burning_and_nothing_that_comes_in() -> None:
    made = town(grown(24), rate("pot", On.NEED, "meals", 6, Per.DAY), burnt(36))
    assert [days(made, h, 84, "stock_lasts") for h in HOURS_OF_DAY] == [2] * len(HOURS_OF_DAY)


def test_what_a_night_brings_at_its_dawn_comes_in_over_the_day() -> None:
    made = town(rate("snares", On.STORE, "meals", 30, Per.NIGHT), rate("pot", On.NEED, "meals", 24, Per.DAY))
    assert [holds(made, h) for h in HOURS_OF_DAY] == [True] * len(HOURS_OF_DAY)


def test_a_full_store_does_not_hide_what_would_come_in_once_there_is_room() -> None:
    """A full store takes only what is drawn, so by day nothing goes into this one: 24 a day still come against 18 burnt."""
    made = small(burnt(18), cards=(line("mill", {"meals": 1}, {"grain": 1}),), counts=("stores_hold",))
    for hour in (0, 18):
        loop = begun(holding(hour * HOUR, meals=36, grain=100), made, hands={"mill": 1})
        assert counted(loop, "stores_hold") is True
