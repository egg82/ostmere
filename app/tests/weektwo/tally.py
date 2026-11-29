"""The calendar days a route's saved end has already counted (dayone/absence/daily.py), saved beside it by
tools/chapter_saves.py, so a chapter played on from that end counts only the days its own play adds instead of every day
from the save's start (verdicts.chapter_days). A day is counted from the saves at its two edges and the lines inside
it, and a play on only appends saves and lines after its start's last save, so a day whose closing edge is at or before
that save counts the same in the play on as in the saved end."""
import json
import os
from collections import Counter

from tests.daythree.play import content as c3
from tests.dayone.absence import daily
from tests.daytwo.play.player import DayTwoPlayer
from tests.weektwo import ends

Days = list[Counter[str]]


def settled(p: DayTwoPlayer) -> int:
    """The whole days of `p`'s play no play on from it can change: those that close at or before its last save."""
    return (min(p.history[-1][0].time, p.save.time) - p.history[0][0].time) // daily.DAY_S


def counted(p: DayTwoPlayer, days: int, have: Days) -> Days:
    """`p`'s first `days` whole calendar days: `have` (counted on an earlier end of the same play) as they are, the rest
    counted from `p`'s saves and lines."""
    assert len(have) <= days, f"{len(have)} days carried into a play of {days}"
    first = p.history[0][0].time + len(have) * daily.DAY_S
    return [*have, *daily.day_counts(p.rules, p.history, p.lines, first, days - len(have), c3.opening3())]


def saved(chapter: str, name: str) -> Days:
    """The days saved at `chapter`'s end on route `name`, or [] where none are (a play from the start counts them all);
    under ends.REQUIRE a saved end with no days beside it is a failure."""
    path = ends.days_path(chapter, name)
    if not ends.available(chapter):
        return []
    assert path.exists() or not os.environ.get(ends.REQUIRE), f"no saved days at {path}: {ends.REWRITE}"
    return read(chapter, name)


def read(chapter: str, name: str) -> Days:
    """The days file at `chapter`'s end on route `name` as it is, [] where there is none."""
    path = ends.days_path(chapter, name)
    return [Counter[str](d) for d in json.loads(path.read_text())["days"]] if path.exists() else []


def at_end(before: str | None, name: str, p: DayTwoPlayer) -> Days:
    """The settled days of `p`, a play on from the end of `before`: the days written there carried, the rest counted. The
    writer reads the file before's manifest is written, which comes at the end of its run."""
    return counted(p, settled(p), read(before, name) if before else [])


def as_json(days: Days) -> str:
    return json.dumps({"days": [dict(sorted(d.items())) for d in days]}, indent=1) + "\n"
