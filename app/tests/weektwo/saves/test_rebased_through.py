"""An older rebased build is the chapters up to its own day (rebased.through): a chapter added after it needs no edit
there."""
from pathlib import Path

import pytest

from ashfall_app.rules.schema import CHAPTERS, CLOSING, DAYS, DAY_FORTY_FOUR, DAY_NINE, DAY_THIRTY
from tests.weektwo.rebased import through


def test_a_build_through_a_day_holds_the_days_up_to_it_then_the_closing_chapters():
    built = through(DAY_NINE)
    assert built[-len(CLOSING):] == CLOSING and built[:-len(CLOSING)] == DAYS[:DAYS.index(DAY_NINE) + 1]
    assert through(DAYS[-1]) == CHAPTERS


@pytest.mark.parametrize("day", DAYS)
def test_a_day_appended_to_the_days_changes_no_older_build(day: Path):
    later = DAYS[-1].with_name("a_day_after_every_other.toml")
    assert later not in DAYS and through(day, (*DAYS, later)) == through(day)


def test_the_newest_build_through_the_new_day_holds_it():
    later = DAYS[-1].with_name("a_day_after_every_other.toml")
    assert through(later, (*DAYS, later)) == (*DAYS, later, *CLOSING)
    assert through(DAY_THIRTY)[-len(CLOSING) - 1] == DAY_THIRTY and DAY_FORTY_FOUR not in through(DAY_THIRTY)
