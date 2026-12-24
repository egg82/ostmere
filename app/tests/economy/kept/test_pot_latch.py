"""When an empty pot holds (EN56, ruling 575): from empty until there is a meal in it for everybody who eats from it, or it is full.
format.md, `no_meal`. Nothing here plants the state: the loop sets it."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.effects import On
from tests.economy.small import OPEN, begun, counted, rate, small, there, through, went
from tests.economy.test_empty_stores import COOKED, HOUR
from tests.economy.towns import holding


def test_the_pot_stays_dry_past_an_hours_worth_until_there_is_a_meal_each() -> None:
    """Eight mouths eat 2 an hour and 3 come in. They are eating in full again at an hour's worth, and it still holds."""
    made = small(rate("digging", On.STORE, "meals", 3), counts=("no_meal",), mouths=8)
    loop = went(begun(holding(meals=0), made, COOKED), Fraction(5, 2))
    assert not loop.economy.pauses and there(loop.economy, "meals") == Fraction(5, 2) and counted(loop, "no_meal") is True
    went(loop, Fraction(11, 2) - Fraction(1, 100))
    assert counted(loop, "no_meal") is True
    went(loop, Fraction(1, 100))
    assert there(loop.economy, "meals") == 8 and counted(loop, "no_meal") is False


def test_a_full_pot_ends_it_where_there_is_no_room_for_a_meal_each() -> None:
    """Forty mouths, and room for 36: 12 come in and 10 are eaten."""
    made = small(rate("digging", On.STORE, "meals", 12), counts=("no_meal",), mouths=40)
    loop = went(begun(holding(meals=0), made, COOKED), Fraction(35, 2))
    assert counted(loop, "no_meal") is True
    went(loop, Fraction(1, 2))
    assert there(loop.economy, "meals") == 36 and counted(loop, "no_meal") is False


def test_a_pot_that_is_low_but_was_never_empty_does_not_hold() -> None:
    made = small(counts=("no_meal",), mouths=8)
    loop = begun(holding(meals=3), made, COOKED)
    assert counted(loop, "no_meal") is False
    assert counted(went(loop, 1), "no_meal") is False


def test_it_cannot_hold_before_anybody_eats_from_the_pot() -> None:
    made = small(counts=("no_meal",), mouths=8)
    assert counted(begun(holding(meals=0), made, OPEN), "no_meal") is False


def test_how_it_stands_does_not_hang_on_how_the_time_was_cut() -> None:
    made = small(rate("digging", On.STORE, "meals", 3), counts=("no_meal",), mouths=8)
    start = holding(meals=2)
    for end in (5 * HOUR, 20 * HOUR):
        whole = through(begun(start, made, COOKED), end)
        parts = begun(start, made, COOKED)
        for stop in range(977, end, 977):
            through(parts, stop)
            parts = begun(replace(parts.economy), made, COOKED)
        through(parts, end)
        whole.now()
        parts.now()
        assert parts.economy == whole.economy
