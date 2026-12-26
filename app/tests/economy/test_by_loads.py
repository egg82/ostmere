"""When a store taken of in loads is full or at nothing (707)."""
from fractions import Fraction

import pytest

from ashfall_app.economy.settling.lumps import by_loads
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


def test_what_the_carts_leave_there_is_never_taken() -> None:
    assert found(0, 500, 96, least=10) == (None, None)
