"""Whether a device is due its reminder now. Pure: everything it reads is an argument."""

from datetime import datetime, timedelta
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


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


def due(visited_at: datetime, after: timedelta, last_sent_at: datetime | None, now: datetime, tz: str,
        from_hour: int, until_hour: int) -> bool:
    """True when the player has been away `after`, no reminder has gone since that visit, and the device's local hour
    is inside the player's window. A visit after the last send re-arms it; nothing else does, so one absence sends at
    most one reminder."""
    if last_sent_at is not None and last_sent_at >= visited_at:
        return False
    if now < visited_at + after:
        return False
    return open_now(now, tz, from_hour, until_hour)


def notice_due(free_at: int | None, wall: datetime | None, written_at: int, sent: int | None, now: datetime) -> bool:
    """True when the save's kept hands-free instant `free_at` (game seconds; `wall` the time it maps to) has passed,
    the save was last written before it (`written_at`, game seconds: a page left open advanced past it, so the player
    saw it), and no notice went for it. One notice per instant, however often it is asked."""
    if free_at is None or wall is None or sent == free_at:
        return False
    return wall <= now and written_at < free_at


def story_state(visited_at: datetime, moment: datetime | None, sent_at: datetime | None,
                now: datetime) -> Literal["none", "sent", "landed"]:
    """Where a device stands on the story notice. `moment`: when the first story moment the player has not seen landed
    (a save's kept catch-up holds it, so it is after the last write). `none`: no moment landed since the visit. `sent`:
    one landed and a notice already went since the visit, so nothing more goes until a visit re-arms it. `landed`: the
    notice is owed."""
    if moment is None or not visited_at < moment <= now:
        return "none"
    if sent_at is not None and sent_at >= visited_at:
        return "sent"
    return "landed"
