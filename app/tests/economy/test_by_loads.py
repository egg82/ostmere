"""When a store taken of in loads is full or at nothing (707)."""
from fractions import Fraction

import pytest

from ashfall_app.economy.settling.lumps import Laid, by_loads
from ashfall_app.engine.core.units import QUANTITY_SCALE

H, DAY = 3600, 86_400


def found(rate: int, there: int, load: int, top: int | None = None, least: int = 0) -> tuple[int | None, int | None]:
    scaled = None if top is None else top * QUANTITY_SCALE
    return by_loads(Fraction(rate), 0, there * QUANTITY_SCALE, scaled, least * QUANTITY_SCALE, load * QUANTITY_SCALE, DAY)


@pytest.mark.parametrize(("rate", "there", "load", "top", "expect"), [
    (-2, 30, 96, None, (None, 15 * H)),      # the town's own use empties it before the cart
    (-1, 200, 96, None, (None, 2 * DAY)),    # 80 are left by the first cart, and the second takes the 56
    (4, 0, 96, None, (None, DAY)),           # what comes in a day is just the load
    (5, 0, 96, None, (None, None)),          # more than the load: never out, however long
    (5, 0, 96, 100, (20 * H, None)),
    (4, 96, 96, 192, (DAY, None)),           # full as the cart comes, and it leaves half
    (0, 0, 96, None, (None, None)),
    (0, 96 * 500, 96, None, (None, None)),   # past the days looked ahead
])
def test_when(rate: int, there: int, load: int, top: int | None, expect: tuple[int | None, int | None]) -> None:
    assert found(rate, there, load, top) == expect


def test_a_rules_loads_are_taken_whole_when_they_are_there() -> None:
    q = QUANTITY_SCALE   # 8 of the 10 are there at first: laid at 600 s, then hourly, and full at 14 just before the third
    assert by_loads(Fraction(12), 0, 8 * q, 14 * q, 0, 0, DAY, laid=(Laid(0, H, 10 * q, 10 * q),)) == (2 * H + 600, None)


def test_what_the_carts_leave_there_is_never_taken() -> None:
    assert found(0, 500, 96, least=10) == (None, None)


@pytest.mark.parametrize(("rate", "past", "load", "expect"), [
    (2, -1, 0, (None, None)),                    # down to its room of 36 in 114 h, and the makers keep it from there
    (-2, -1, 0, (None, 114 * H + 18 * H)),       # down to it at one an hour, and on at two once its makers are back
    (6, -1, 96, (DAY + H, 2 * DAY)),             # 30 are left by the first cart: full an hour on, and the second takes all the 36
    (0, -1, 96, (None, 2 * DAY)),                # 30 are left by the first cart, and the second takes them
])
def test_past_its_room_only_what_takes_from_it_moves_it(rate: int, past: int, load: int, expect: tuple[int | None, int | None]) -> None:
    got = by_loads(Fraction(rate), 0, 150 * QUANTITY_SCALE, 36 * QUANTITY_SCALE, 0, load * QUANTITY_SCALE, DAY, Fraction(past))
    assert got == expect
