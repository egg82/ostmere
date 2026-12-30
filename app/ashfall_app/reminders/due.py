"""Whether a device is due its reminder now. Pure: everything it reads is an argument."""

import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

APART = timedelta(minutes=json.loads(Path(__file__).with_name("apart.json").read_text(encoding="utf-8")))
"""Between two notifications of a device, whatever their kinds, and between a player's leaving and the first of the five."""


def local_hour(now: datetime, tz: str) -> int | None:
    """The hour of day at `now` in zone `tz`; None for a name that is not a zone (it never matches the window)."""
    try:
        return now.astimezone(ZoneInfo(tz)).hour
    except (ZoneInfoNotFoundError, ValueError):
        return None


def in_window(hour: int, from_hour: int, until_hour: int) -> bool:
    """Whether `hour` falls from `from_hour` up to `until_hour`. A window may wrap past midnight (22 until 7);
    equal ends mean any hour."""
    if from_hour == until_hour:
        return True
    if from_hour < until_hour:
        return from_hour <= hour < until_hour
    return hour >= from_hour or hour < until_hour


def open_now(now: datetime, tz: str, from_hour: int, until_hour: int) -> bool:
    """Whether the device's local hour at `now` is inside its notification times."""
    hour = local_hour(now, tz)
    return hour is not None and in_window(hour, from_hour, until_hour)


def spaced(now: datetime, *sent: datetime | None) -> bool:
    """Whether each notification that went before now went at least APART ago."""
    return all(at is None or now >= at + APART for at in sent)


def due(visited_at: datetime, after: timedelta, last_sent_at: datetime | None, now: datetime, tz: str,
        from_hour: int, until_hour: int, told_at: datetime | None = None) -> bool:
    """True when the player has been away `after`, no reminder has gone since that visit, the last notice of another kind
    (`told_at`) is APART ago, and the device's local hour
    is inside the player's window. A visit after the last send re-arms it; nothing else does, so one absence sends at
    most one reminder."""
    if last_sent_at is not None and last_sent_at >= visited_at:
        return False
    if now < visited_at + after or not spaced(now, told_at):
        return False
    return open_now(now, tz, from_hour, until_hour)


def notice_due(free_at: int | None, wall: datetime | None, written_at: int, sent: int | None, now: datetime) -> bool:
    """True when the save's kept hands-free instant `free_at` (game seconds; `wall` the time it maps to) has passed,
    the save was last written before it (`written_at`, game seconds: a page left open advanced past it, so the player
    saw it), and no notice went for it. One notice per instant, however often it is asked."""
    if free_at is None or wall is None or sent == free_at:
        return False
    return wall <= now and written_at < free_at


def story_sent(visited_at: datetime, sent_at: datetime | None) -> bool:
    """Whether a story notice already went since the visit: nothing more goes in this absence, and a visit re-arms it."""
    return sent_at is not None and sent_at >= visited_at


def story_landed(visited_at: datetime, moment: datetime | None, now: datetime) -> bool:
    """Whether a story moment landed unseen since the visit, by `now`."""
    return moment is not None and visited_at < moment <= now
