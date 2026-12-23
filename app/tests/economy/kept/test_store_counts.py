"""Ruling 456: whether the meals store is long or holding, and a count of days with and without what comes in."""
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Fact, Name, Value
from ashfall_app.design.effects import On, Per
from ashfall_app.design.saying.sums import NeverOut
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.saying.numbers import TownNumbers
from ashfall_app.economy.state import Economy
from tests.economy.small import HOUR, OPEN, Played, counted, rate, small, there, through
from tests.economy.towns import facts_of, holding

FED: dict[Name, Value] = {**OPEN, (Fact.STAGE, "cook_pot"): 1}
"""The pot stands, so two people eat 12 meals a day."""


def town(coming: int) -> Catalogue:
    """`coming` meals a day come in."""
    income = (rate("grow", On.STORE, "meals", coming, Per.DAY),) if coming else ()
    return small(*income, counts=("stores_long", "stores_hold"), mouths=2)


def counts(meals: int, coming: int = 0) -> list[Value]:
    loop = Played(holding(meals=meals), town(coming), FED)
    return [counted(loop, name) for name in ("stores_long", "stores_hold")]


def test_the_store_is_long_past_thirty_days_of_what_is_in_it_whatever_comes_in() -> None:
    assert [counts(361)[0], counts(360)[0], counts(360, coming=24)[0]] == [True, False, False]


def test_the_store_holds_where_what_comes_in_covers_what_is_eaten() -> None:
    assert [counts(24, coming)[1] for coming in (0, 11, 12, 13)] == [False, False, True, True]


def test_an_empty_store_that_too_little_comes_into_is_not_holding() -> None:
    assert counts(0, coming=6)[1] is False


def test_with_nobody_eating_it_is_not_long() -> None:
    loop = Played(holding(meals=1000), town(0), OPEN)
    assert [counted(loop, "stores_long"), counted(loop, "stores_hold")] == [False, True]


def test_the_store_stops_being_long_at_the_same_instant_however_the_span_is_cut() -> None:
    """Ore comes in only while it is long, so its amount says when that ended: an hour in."""
    mined = rate("mine", On.STORE, "ore", 1, when=Atom(Fact.STATE, "stores_long"))
    made = small(mined, counts=("stores_long",), mouths=2)

    def played(stops: list[int]) -> Economy:
        economy = holding(meals=361, ore=0)
        for stop in stops:
            economy = through(Played(economy, made, FED), stop).economy
        return economy
    assert there(played([3 * HOUR]), "ore") == 2
    assert played([3 * HOUR]) == played([HOUR, 2 * HOUR - 1, 2 * HOUR, 3 * HOUR])


def days(kind: str, meals: int, coming: int) -> Fraction:
    made = town(coming)
    got = TownNumbers(holding(meals=meals), made, facts_of(made, FED))(Ref(kind, ("meals",), f"{kind}:meals"))
    assert isinstance(got, Fraction)
    return got


def test_a_count_of_days_reckons_with_what_comes_in_unless_it_goes_by_what_is_there() -> None:
    assert [days("lasts", 24, 6), days("stock_lasts", 24, 6), days("stock_lasts", 24, 24)] == [4, 2, 2]


def test_a_store_that_is_not_going_down_has_no_days_and_an_empty_one_that_is_has_none_left() -> None:
    for coming in (12, 20):
        with pytest.raises(NeverOut):
            days("lasts", 24, coming)
    assert days("lasts", 0, 6) == 0
