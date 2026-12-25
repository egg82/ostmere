"""How many raids a season brings to the road, and on which days (EN140, EN69)."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.game.calendar import Calendar, first_days
from tests.economy.nights.road import CLEAR, LONE_7, NO_LINE, STILL, dawns, raids_on
from tests.economy.towns import holding

ALWAYS = frozenset(range(99))


@pytest.mark.parametrize(("season", "days"), [({}, [3, 5, 7, 9]), (CLEAR, [3, 6, 9]), (STILL, [5, 9])])
def test_a_seasons_raids_fall_evenly_up_to_its_tenth_day(made: Catalogue, season: Mapping[Name, Value], days: list[int]) -> None:
    assert raids_on(dawns(made, holding(meals=900), 10, season, first=ALWAYS)) == days


@pytest.mark.parametrize(("season", "days"), [({}, [2, 4, 6, 7]), (CLEAR, [3, 5, 7]), (STILL, [4, 7])])
def test_and_evenly_over_each_seven_days_after(made: Catalogue, season: Mapping[Name, Value], days: list[int]) -> None:
    out = raids_on(dawns(made, holding(meals=900), 15, season))
    assert out == [*days, *(d + 7 for d in days)]


def test_none_falls_on_the_dawn_that_finds_the_question_seen(made: Catalogue) -> None:
    first = dawns(made, holding(meals=900), 2)
    assert [list(e.raids.due_part.values()) for e in first] == [[0], [571429]]


def test_no_raid_comes_past_a_week_unseen_and_the_part_waits(made: Catalogue) -> None:
    away = dawns(made, holding(meals=900), 28, seen=frozenset(range(4)))
    assert raids_on(away) == [2] and away[3].raids.due_part == away[-1].raids.due_part


def test_the_lone_wolves_part_is_added_up_over_the_seasons(made: Catalogue) -> None:
    """r_lone_7 is 33 in the hundred, so three seasons of it alone come a day short of a whole."""
    assert raids_on(dawns(made, holding(meals=900), 30, {**NO_LINE, **LONE_7})) == [22]


def test_a_warded_post_keeps_the_lone_wolves_part_at_none_and_never_below(made: Catalogue) -> None:
    warded = {**LONE_7, (Fact.OPENED, "ii-6"): True, (Fact.STATE, "ward_post"): True}
    assert raids_on(dawns(made, holding(meals=900), 8, warded)) == [2, 4, 6, 7]


def test_the_first_days_are_those_up_to_the_tenth_and_none_after_the_ending() -> None:
    at = Calendar(0)
    assert [first_days(replace(at, days=n), 3) for n in (3, 4, 12, 13)] == [False, True, True, False]
    assert not first_days(replace(at, days=4, resumed=1), 3)
