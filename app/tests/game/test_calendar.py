"""EN11, EN63, EN66, EN147 and rulings 1 and 2: each scenario is one calendar, moved and read."""
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from ashfall_app.game.calendar import (
    DAWN_HOUR,
    DAY,
    NEW_VISIT,
    Asks,
    Calendar,
    Look,
    dawn,
    days_since,
    first_dawn,
    look_in,
    next_dawn,
    next_turn,
    resume,
    since,
    turns,
    seen_week,
    visited_since,
)

FIRST = 20_000


def pass_dawns(calendar: Calendar, count: int) -> Calendar:
    for _ in range(count):
        calendar = dawn(calendar).calendar
    return calendar


def come(calendar: Calendar, now: int, asks: Asks = Asks.OPENS) -> Look:
    while next_dawn(calendar) <= now:
        calendar = dawn(calendar).calendar
    return look_in(calendar, now, asks)


def on_day(day: int, hour: int = 1) -> int:
    """`hour` after that day's dawn, day 1 starting with the first."""
    return FIRST + (day - 1) * DAY + hour * 3_600


@pytest.mark.parametrize(("second_of_day", "dawn_in"), [
    (DAWN_HOUR * 3_600, DAY), (DAWN_HOUR * 3_600 - 1, 1), (0, DAWN_HOUR * 3_600), (DAY - 1, DAWN_HOUR * 3_600 + 1),
])
def test_a_save_that_begins_at_dawn_waits_a_day_for_its_first(second_of_day: int, dawn_in: int):
    assert first_dawn(second_of_day) == dawn_in


def test_ten_days_away_move_days_by_ten_and_visited_by_one():
    there = come(Calendar(FIRST), on_day(1)).calendar
    then = since(there)
    back = come(there, on_day(11)).calendar
    assert (days_since(back, then), visited_since(back, then)) == (10, 1)
    assert (days_since(there, then), visited_since(there, then)) == (0, 0)


def test_a_day_has_passed_with_a_dawn_and_not_with_a_day_of_hours():
    late = come(Calendar(FIRST), FIRST - 60).calendar
    soon = come(late, FIRST + 60)
    assert days_since(soon.calendar, since(late)) == 1 and soon.after_night
    assert days_since(come(late, FIRST + DAY - 1).calendar, since(late)) == 1


@pytest.mark.parametrize(("asks", "gap", "began"), [
    (Asks.OPENS, 1, True), (Asks.READS, NEW_VISIT - 1, False), (Asks.READS, NEW_VISIT, True),
    (Asks.ACTS, NEW_VISIT - 1, False), (Asks.ACTS, NEW_VISIT, True),
])
def test_a_visit_begins_on_opening_or_after_an_hour(asks: Asks, gap: int, began: bool):
    there = come(Calendar(FIRST), on_day(1)).calendar
    got = come(there, on_day(1) + gap, asks)
    assert (got.began, got.after_night) == (began, False)
    assert got.calendar.visits == there.visits + began and got.calendar.visited_days == there.visited_days


def test_after_a_dawn_a_page_left_open_begins_a_visit_only_when_the_player_acts():
    there = come(Calendar(FIRST), FIRST + DAY - 30).calendar
    left_open = come(there, FIRST + DAY + 30, Asks.READS)
    assert not left_open.began and left_open.calendar.visited_days == (0, 1) and left_open.calendar.days == 2
    acted = come(left_open.calendar, FIRST + DAY + 60, Asks.ACTS)
    assert acted.began and acted.after_night and acted.calendar.visited_days == (0, 1, 2)
    assert not come(acted.calendar, FIRST + DAY + 90, Asks.ACTS).began


def test_just_back_holds_for_one_visit_and_not_for_one_who_always_comes_every_three_days():
    calendar, seen = Calendar(FIRST), list[tuple[int, bool]]()
    for day in (1, 4, 7, 8, 10, 11, 71):
        calendar = come(calendar, on_day(day)).calendar
        seen.append((calendar.away, calendar.just_back))
    assert seen == [(1, False), (3, True), (3, False), (1, False), (2, False), (1, False), (60, True)]
    again = come(calendar, on_day(71, 3)).calendar
    assert (again.away, again.just_back) == (0, False)


def test_sixty_days_away_after_the_ending_give_one_turn_and_the_next_comes_seven_days_after_the_visit():
    calendar = resume(come(Calendar(FIRST), on_day(1)).calendar)
    start = since(calendar)
    calendar = come(calendar, on_day(3)).calendar
    back = come(calendar, on_day(63)).calendar
    assert (days_since(back, start), turns(back), back.away) == (7, 1, 60)
    assert turns(pass_dawns(back, 6)) == 1
    seventh = dawn(pass_dawns(back, 6))
    assert seventh.turn and turns(seventh.calendar) == 2
    assert turns(pass_dawns(back, 60)) == 2


def test_the_thirty_fourth_turn_comes_like_the_first():
    calendar = replace(resume(Calendar(FIRST)), dawns=237, days=237, visited_days=(0, 237))
    assert turns(calendar) == 33
    got = dawn(calendar)
    assert got.turn and turns(got.calendar) == 34


def test_before_the_ending_no_day_is_held_and_no_dawn_is_a_turn():
    calendar = Calendar(FIRST)
    for _ in range(30):
        got = dawn(calendar)
        calendar = got.calendar
        assert not got.turn
    assert calendar.days == calendar.dawns == 30 and turns(calendar) == 0
    assert resume(replace(resume(calendar), days=40)).resumed == 30


def test_a_dawn_says_whether_the_day_that_ended_was_looked_in_on():
    there = come(Calendar(FIRST), on_day(1)).calendar
    after = dawn(there)
    assert after.visited and not dawn(after.calendar).visited


def test_a_clock_set_back_is_read_as_the_last_time_and_a_dawn_not_counted_is_refused():
    there = come(Calendar(FIRST), on_day(1)).calendar
    assert look_in(there, 0, Asks.READS).calendar == there
    with pytest.raises(ValueError, match="hasn't been counted"):
        look_in(there, next_dawn(there), Asks.READS)


ZONES = ("UTC", "America/New_York", "Asia/Kathmandu", "Pacific/Kiritimati", "Australia/Lord_Howe", "America/St_Johns", "Europe/London")
WHEN = st.datetimes(datetime(2026, 1, 1), datetime(2030, 1, 1), timezones=st.just(UTC))


def begun(zone: str, at: datetime) -> tuple[Calendar, datetime]:
    here = at.replace(microsecond=0).astimezone(ZoneInfo(zone))
    return Calendar(first_dawn(here.hour * 3_600 + here.minute * 60 + here.second)), here


@settings(max_examples=150, deadline=None, derandomize=True)
@given(st.sampled_from(ZONES), WHEN)
def test_the_first_dawn_is_the_next_dawn_hour_on_the_players_clock(zone: str, at: datetime):
    calendar, here = begun(zone, at)
    assert 0 < calendar.first_dawn <= DAY
    shown = here.replace(tzinfo=None) + timedelta(seconds=calendar.first_dawn)
    assert (shown.hour, shown.minute, shown.second) == (DAWN_HOUR, 0, 0)


@settings(max_examples=60, deadline=None, derandomize=True)
@given(st.sampled_from(ZONES), WHEN, st.integers(0, 400))
def test_dawns_are_a_day_apart_through_a_clock_change(zone: str, at: datetime, count: int):
    calendar, here = begun(zone, at)
    later = here.astimezone(UTC) + timedelta(seconds=next_dawn(pass_dawns(calendar, count)))
    start = here.astimezone(UTC) + timedelta(seconds=calendar.first_dawn)
    assert later - start == timedelta(days=count)
    moved = later.astimezone(ZoneInfo(zone))
    assert abs((moved.hour - DAWN_HOUR) * 60 + moved.minute) <= 60


def test_a_clock_change_moves_dawn_by_its_hour_and_skips_none():
    calendar, here = begun("America/New_York", datetime(2026, 3, 7, 17, 0, tzinfo=UTC))
    after = here.astimezone(UTC) + timedelta(seconds=next_dawn(pass_dawns(calendar, 1)))
    assert after.astimezone(ZoneInfo("America/New_York")).hour == DAWN_HOUR + 1


GAPS = st.lists(st.tuples(st.integers(0, 70 * DAY), st.sampled_from(Asks)), max_size=12)


@settings(max_examples=60, deadline=None, derandomize=True)
@given(st.integers(1, DAY), GAPS, st.booleans())
def test_the_counts_agree_after_any_visits(first: int, gaps: list[tuple[int, Asks]], ended: bool):
    calendar, now = Calendar(first), 0
    if ended:
        calendar = resume(calendar)
    for gap, asks in gaps:
        before, now = calendar, now + gap
        got = come(calendar, now, asks)
        calendar = got.calendar
        assert calendar.dawns == (0 if now < first else (now - first) // DAY + 1)
        assert calendar.visited_days == tuple(sorted(set(calendar.visited_days))) and calendar.visited_days[-1] <= calendar.dawns
        assert got.began or calendar.visited_days == before.visited_days
        assert days_since(calendar, since(before)) == calendar.dawns - before.dawns or (ended and turns(calendar) == turns(before) + 1)
        assert turns(calendar) - turns(before) <= 1 or not ended
        assert visited_since(calendar, since(before)) == got.after_night


def test_the_clocks_next_turn_is_after_the_moment_it_is_asked_for() -> None:
    dusk = FIRST + DAY // 2
    assert [next_turn(Calendar(FIRST), at) for at in (0, FIRST - 1, FIRST, dusk - 1, dusk, FIRST + DAY)] == [
        FIRST, FIRST, dusk, dusk, FIRST + DAY, dusk + DAY]


def test_a_week_is_seen_for_the_seven_dawns_after_a_visit():
    away = Calendar(FIRST)
    seen = list[bool]()
    for _ in range(9):
        away = dawn(away).calendar
        seen.append(seen_week(away))
    assert seen == [True] * 7 + [False] * 2
