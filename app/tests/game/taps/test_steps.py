"""How many taps a stage takes (SC23): by its work, never more than an hour each, and more work never fewer."""
from fractions import Fraction
from itertools import pairwise

import pytest

from ashfall_app.economy.cardlife.stage_steps import steps


@pytest.mark.parametrize(("minutes", "count"), [(1, 1), (10, 1), (11, 2), (40, 4), (60, 6), (120, 6), (240, 12), (12 * 60, 24), (24 * 60, 24), (48 * 60, 48)])
def test_the_steps_of_the_law(minutes: int, count: int) -> None:
    assert steps(Fraction(minutes, 60)) == count


def test_more_work_never_takes_fewer_and_none_is_over_an_hour() -> None:
    counts = [steps(Fraction(minutes, 60)) for minutes in range(1, 500 * 60 + 1)]
    assert len(counts) == 30_000 and all(a <= b for a, b in pairwise(counts))
    assert all(Fraction(minutes, 60) <= count for minutes, count in enumerate(counts, 1))
