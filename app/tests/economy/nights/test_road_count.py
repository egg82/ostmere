"""How many raids a season brings to the road, and on which days (EN140, EN69)."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.game.calendar import Calendar, first_days
from ashfall_app.economy.nights.raids import A_RAID, ROAD
from ashfall_app.economy.nights.road import LINE_LEFT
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
    """r_lone_7 is 34 in the hundred, so three seasons of it alone bring a whole raid and keep 2."""
    out = dawns(made, holding(meals=900), 30, {**NO_LINE, **LONE_7})
    assert raids_on(out) == [21] and out[21].raids.due_part[ROAD] * 100 // A_RAID == 2


@pytest.mark.parametrize(("season", "first", "days"), [
    ({}, ALWAYS, [3, 5]), ({}, frozenset[int](), [2, 4]), (CLEAR, ALWAYS, [3, 6, 9]), (STILL, ALWAYS, [5, 9])])
def test_two_of_the_drifts_raids_are_past_when_the_line_is_new(made: Catalogue, season: Mapping[Name, Value], first: frozenset[int], days: list[int]) -> None:
    assert raids_on(dawns(made, holding(meals=900), 10, season, first=first, new=True)) == days


def test_the_period_after_brings_all_four(made: Catalogue) -> None:
    assert raids_on(dawns(made, holding(meals=900), 15, new=True, paid=frozenset({7}))) == [2, 4, 9, 11, 13, 14]


def test_lone_wolves_before_the_line_are_not_the_lines_first_period(made: Catalogue) -> None:
    before = dawns(made, holding(meals=900), 3, {**NO_LINE, **LONE_7}, new=True)[-1]
    assert LINE_LEFT not in before.tallies and dawns(made, before, 10, new=True)[-1].tallies[LINE_LEFT] == 0


def test_a_warded_post_keeps_the_lone_wolves_part_at_none_and_never_below(made: Catalogue) -> None:
    warded = {**LONE_7, (Fact.OPENED, "ii-6"): True, (Fact.STATE, "ward_post"): True}
    assert raids_on(dawns(made, holding(meals=900), 8, warded)) == [2, 4, 6, 7]


def test_the_first_days_are_those_up_to_the_tenth_and_none_after_the_ending() -> None:
    at = Calendar(0)
    assert [first_days(replace(at, days=n), 3) for n in (3, 4, 12, 13)] == [False, True, True, False]
    assert not first_days(replace(at, days=4, resumed=1), 3)
