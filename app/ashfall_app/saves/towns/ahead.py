"""Towns played forward while their players are away (jobs/keep_ahead.py), so that a return opens at once. An open settles all the
time since the last one, and `api.advance` to a and then to b is `api.advance` to b, so a town that is played a part at a time is the
town that an open would have made. Only time moves: nobody has looked in.

A request wins. No lock is held while a town is played, and the write goes only over a row that no request has written since it was
read. The job moves neither `rev` nor `written_at` (db/towns.py `play_on`): a request in flight lands as if the job had not run, and
the time of the last write still tells that somebody is playing. A town that fails is put back as the run found it.

What comes about meanwhile is noted for the notices (db/stored/town_news.py) by the write that brings it, where a device takes one of it.
What stands for a while, idle hands and needs, is compared from one write to the next, the first time with the town as it was last left. So is
what an open would tell: a scene that waited for another visit already when the player left hasn't come about since."""
import logging
import time
from dataclasses import asdict, dataclass
from datetime import timedelta
from enum import Enum

from sqlalchemy import Engine

from ... import logs
from ...clock import Clock
from ...db import towns as rows
from ...db import unit
from ...db.stored import town_news
from ...design.catalogue import Catalogue
from ...game import api, calendar
from ...game.save import LaterFormatError, Save
from ...game.town.news import News
from ..wall import game_now
from .phases import who
from .service import written
from .stored import read

BEHIND_S = 3600
"""A town is played on once it is this far behind its clock."""
QUIET = timedelta(minutes=5)
"""A town that a request has written this lately is left to its player."""
NOTHING = frozenset[str]()
CHUNK_S = calendar.DAY
"""Game seconds played between one write and the next, so that a run that is cut off has kept what it reached."""

log = logging.getLogger("ashfall.towns")


class Came(Enum):
    MOVED = "moved"
    """Up to its clock, or as far as the run's time allowed."""
    PASSED = "passed"
    """A request has had the town since it was picked."""
    NEWER = "newer"
    """Saved by a later build."""
    FAILED = "failed"


@dataclass(frozen=True)
class Counts:
    looked: int = 0
    moved: int = 0
    passed: int = 0
    newer: int = 0
    failed: int = 0
    left: int = 0
    """Picked, and not reached before the run's time was up."""


@dataclass(frozen=True)
class _Picked:
    account_id: int
    row: rows.TownRow
    wanted: frozenset[str]
    """What its devices take a notice of. With none, nothing is looked for."""
    noted: frozenset[str]
    """What has come about already since the row was written."""


def keep(engine: Engine, catalogue: Catalogue, clock: Clock, run_s: float) -> Counts:
    """One run over the towns that have fallen behind, the furthest first, for `run_s` wall seconds and the step under way."""
    t0 = time.perf_counter()
    end = t0 + run_s
    with unit.read(engine) as conn:
        found = rows.behind(conn, clock(), BEHIND_S, QUIET)
    longest = found[0][1] if found else 0
    logs.info(log, "towns.ahead_start", towns=len(found), longest_behind_s=longest)
    came: list[Came] = []
    slowest = 0.0
    for account_id, _ in found:
        began = time.perf_counter()
        if began >= end:
            break
        came.append(_town(engine, catalogue, clock, account_id, end))
        slowest = max(slowest, time.perf_counter() - began)
    counts = Counts(looked=len(came), moved=came.count(Came.MOVED), passed=came.count(Came.PASSED), newer=came.count(Came.NEWER),
                    failed=came.count(Came.FAILED), left=len(found) - len(came))
    logs.info(log, "towns.ahead_end", **asdict(counts), longest_behind_s=longest, slowest_ms=int(slowest * 1000),
              ms=int((time.perf_counter() - t0) * 1000))
    return counts


def _town(engine: Engine, catalogue: Catalogue, clock: Clock, account_id: int, end: float) -> Came:
    try:
        with unit.read(engine) as conn:
            row = rows.town(conn, account_id)
            wanted = town_news.wanted(conn, account_id)
            noted = town_news.noted(conn, account_id, row.written_at) if row and wanted else NOTHING
        if row is None or row.written_at >= clock() - QUIET:
            return Came.PASSED
        found = read(row.state, catalogue)
        try:
            return _played(engine, catalogue, clock, _Picked(account_id, row, wanted, noted), found, end)
        except Exception:
            with unit.begin(engine) as conn:
                rows.play_on(conn, account_id, row.rev, row.written_at, written(found))
            raise
    except LaterFormatError:
        return Came.NEWER
    except Exception:
        log.error("town.ahead_failed", extra={"fields": {"account": who(account_id)}}, exc_info=True)   # the type chain, never a message
        return Came.FAILED


def _played(engine: Engine, catalogue: Catalogue, clock: Clock, of: _Picked, save: Save, end: float) -> Came:
    """A chunk at a time up to its clock, each written, so that a run that is killed has kept what it reached."""
    to, story = game_now(of.row.started_at, clock(), save.economy.time), News.STORY in of.wanted - of.noted
    waited = api.untold(save, catalogue) if story else NOTHING
    while True:
        gone = api.advance(save, catalogue, min(to, save.economy.time + CHUNK_S), lambda: time.perf_counter() >= end)
        there = gone.save.economy.time >= to or time.perf_counter() >= end
        came, over = api.news_of(save, gone, catalogue) if of.wanted else (NOTHING, NOTHING)
        if there and story and api.untold(gone.save, catalogue) - waited:
            came |= {News.STORY}
        save = gone.save
        with unit.begin(engine) as conn:
            if not rows.play_on(conn, of.account_id, of.row.rev, of.row.written_at, written(save)):
                return Came.PASSED
            town_news.note(conn, of.account_id, of.row.written_at, clock(), came & of.wanted, over)
        if there:
            return Came.MOVED
