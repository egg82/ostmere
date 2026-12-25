"""Dawns and visits (EN11, EN63, EN66, EN147 and the rulings 1 and 2 of engine.md's section 13). Times are seconds since the save
began and are always passed in.

A save has two counts of days. `dawns` is the real one. `days` is the story's, which `days:` reads: the same until the town starts
again after the ending, and from then on it waits for the player."""
from dataclasses import dataclass, replace
from enum import Enum

from ..economy.nights.road import TENTH_DAY
from ..economy.plan import NIGHTFALL
from ..economy.steps import Dawn
from ..story.state import Since
from .drawn import Light

DAY = 86_400
WEEK = 7
"""Days between turns after the ending (EN66)."""
DAWN_HOUR = 5
"""On the player's clock as the save begins. It decides `first_dawn`, which the save keeps, so a new hour is for new saves alone."""
NEW_VISIT = 3_600
"""Seconds since the page last asked for anything that make the next request a new visit (section 13, 1)."""
LONG_AWAY = 3
"""Days away that make a visit `just_back`, as format.md's "Conditions" has it."""


@dataclass(frozen=True)
class Kept:
    """The light that the opening's story left the town in, which stays until the clock has it (ruling 547a)."""

    light: Light
    until: int


@dataclass(frozen=True)
class Calendar:
    """A dawn is every 86,400 seconds from `first_dawn`."""

    first_dawn: int
    """In seconds since the save began, from the time zone given to new_save. It doesn't move."""
    dawns: int = 0
    days: int = 0
    """The story's count. It stands still on the day of a turn after the ending until somebody looks in (EN147)."""
    resumed: int | None = None
    """`days` as the town started again after the ending. None before."""
    visits: int = 0
    visited_days: tuple[int, ...] = (0,)
    """The count of dawns on each day looked in, oldest first. The day the save begins is one."""
    last_seen: int = 0
    """When the page last asked for anything, for the hour that makes a new visit."""
    away: int = 0
    """Dawns between this visit's day and the last day looked in before it."""
    just_back: bool = False
    """Both are this visit's, and stand until the next."""
    kept: Kept | None = None
    """From the hand-over on. It is never taken away: after its `until` it says nothing."""


class Asks(Enum):
    """What the page is doing as it asks."""

    OPENS = "opens"
    READS = "reads"
    """A page that was open already. It may be open with nobody at it, so a dawn alone doesn't make this a visit."""
    ACTS = "acts"


@dataclass(frozen=True)
class Look:
    calendar: Calendar
    began: bool
    after_night: bool
    """The visit is the first since a dawn: what the sheets' `light` waits for."""


@dataclass(frozen=True)
class Dawned:
    calendar: Calendar
    visited: bool
    """Somebody looked in on the day that has just ended."""
    turn: bool
    """After the ending: a season turns with this dawn. Before it the story turns them (EN63)."""


def first_dawn(second_of_day: int) -> int:
    """From the player's own clock as the save begins, in seconds since their midnight. A save that begins at dawn has its first a day
    later."""
    if not 0 <= second_of_day < DAY:
        raise ValueError(f"{second_of_day} isn't a time of day")
    return (DAWN_HOUR * 3_600 - second_of_day - 1) % DAY + 1


def next_dawn(calendar: Calendar) -> int:
    return calendar.first_dawn + calendar.dawns * DAY


def next_turn(calendar: Calendar, at: int) -> int:
    """The clock's next dawn or nightfall after `at`."""
    return at + NIGHTFALL - (at - calendar.first_dawn) % NIGHTFALL


def since(calendar: Calendar) -> Since:
    """The stamp for something that happens now."""
    return Since(calendar.days, len(calendar.visited_days))


def days_since(calendar: Calendar, then: Since) -> int:
    return calendar.days - then.dawn


def visited_since(calendar: Calendar, then: Since) -> int:
    """Days looked in after the one it happened on."""
    return len(calendar.visited_days) - then.visited


def dawn(calendar: Calendar) -> Dawned:
    """The next dawn, at `next_dawn`."""
    visited = calendar.visited_days[-1] == calendar.dawns
    gone = None if calendar.resumed is None else calendar.days - calendar.resumed
    held = gone is not None and gone > 0 and gone % WEEK == 0 and not visited
    now = replace(calendar, dawns=calendar.dawns + 1, days=calendar.days + (not held))
    return Dawned(now, visited, gone is not None and not held and (gone + 1) % WEEK == 0)


def bill_day(calendar: Calendar, turned: Since, began: int | None) -> int:
    """The bill's day 1, as `days` counts: the day of the turn, or that of the instant it `began` where it has waited."""
    if began is None:
        return turned.dawn
    dawns = 0 if began < calendar.first_dawn else (began - calendar.first_dawn) // DAY + 1
    return calendar.days - (calendar.dawns - dawns)


def seen_week(calendar: Calendar) -> bool:
    """Somebody has looked in within the seven days that end with the dawn that has just been counted."""
    return calendar.visited_days[-1] >= calendar.dawns - WEEK


def paid_on(calendar: Calendar, first: int) -> Dawn | None:
    """What of the season's bill falls due with the dawn that has just been counted (EN64), `first` being the bill's day 1.
    Nothing for a week that nobody looked in: the seven days that end with this dawn."""
    past = calendar.days - first - TENTH_DAY
    if past < 0 or past % WEEK or not seen_week(calendar):
        return None
    return Dawn.WEEK if past else Dawn.TENTH_DAY


def first_days(calendar: Calendar, first: int) -> bool:
    """The dawn that has just been counted ends one of the bill's days before its tenth. After the ending every period is a week (EN140)."""
    return calendar.resumed is None and 0 < calendar.days - first <= TENTH_DAY


def next_paid(calendar: Calendar, first: int) -> dict[Dawn, int]:
    """When each of the bill's dawns next comes, as `paid_on` has it for somebody who looks in meanwhile."""
    past = calendar.days - first - TENTH_DAY
    ahead = {Dawn.TENTH_DAY: -past, Dawn.WEEK: WEEK - past} if past < 0 else {Dawn.WEEK: WEEK - past % WEEK}
    return {what: next_dawn(calendar) + (days - 1) * DAY for what, days in ahead.items()}


def resume(calendar: Calendar) -> Calendar:
    """The town starts again after the ending. A second time changes nothing."""
    return calendar if calendar.resumed is not None else replace(calendar, resumed=calendar.days)


def turns(calendar: Calendar) -> int:
    """How many seasons have turned since the ending, with no top (EN147)."""
    return 0 if calendar.resumed is None else (calendar.days - calendar.resumed) // WEEK


def look_in(calendar: Calendar, now: int, asks: Asks) -> Look:
    """A request from the page. The dawns up to `now` must have been counted. A `now` before the last request is read as that one."""
    now = max(now, calendar.last_seen)
    if now >= next_dawn(calendar):
        raise ValueError(f"the dawn at {next_dawn(calendar)} comes before {now} and hasn't been counted")
    seen = replace(calendar, last_seen=now)
    new_day = calendar.dawns > calendar.visited_days[-1]
    if not (asks is Asks.OPENS or now - calendar.last_seen >= NEW_VISIT or (asks is Asks.ACTS and new_day)):
        return Look(seen, False, False)
    away = calendar.dawns - calendar.visited_days[-1]
    return Look(replace(
        seen, visits=calendar.visits + 1, away=away, just_back=away >= LONG_AWAY > calendar.away,
        visited_days=(*calendar.visited_days, calendar.dawns) if new_day else calendar.visited_days,
    ), True, new_day)
