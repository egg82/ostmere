"""When the first story moment the player has not seen landed (docs/design/reminders.md, "The story notice").

A story moment is the landing of what the wait line's countdown counts down to ("something new in X") when it tells a
story line: a trigger whose wait is the clock alone (rules/goals.py, kind `clock`) and whose outcome carries a line the
content authors as kind `story` (`[line_kinds]`). Some such countdowns end on an unlock or a time of day with no line;
those are not moments. While the player is away the reminders job keeps their save's catch-up ahead (saves/ahead.py), with
the lines it logged; those are after the last write, so the player has not seen them. A kept catch-up that no longer
fits the row (a decision or write since) says nothing."""

import logging
from collections.abc import Collection
from datetime import datetime, timedelta

from sqlalchemy import Connection

from .. import engine as e
from .. import logs
from ..db import saves as rows
from ..rules.goals import goal_defs
from ..rules.schema import Opening
from ..db.stored import ahead as kept_rows
from .ahead import base_of, lines_from_json

_log = logging.getLogger("ashfall.saves")


def first_moment(conn: Connection, save_id: int, account_id: int, keys: Collection[str]) -> datetime | None:
    """The wall time of the earliest line of `keys` (moment_keys) in the save's kept catch-up, or None when it holds none."""
    row, rec = rows.save(conn, save_id, account_id), kept_rows.kept(conn, save_id)
    if row is None or rec is None or rec.base != base_of(row) or rec.game_time <= row.game_time:
        return None
    try:
        logged = lines_from_json(rec.lines)
    except e.StateFormatError:
        logs.warning(_log, "story.ahead_unreadable", save=save_id)
        return None
    times = [ln.time for ln in logged if ln.time > row.game_time and str(ln.key) in keys]
    return row.started_at + timedelta(seconds=min(times)) if times else None


def moment_keys(o: Opening, rules: e.Rules) -> frozenset[str]:
    """The story lines of the triggers a wait line's countdown counts down to: what landing them tells."""
    defs = goal_defs(o, rules)
    return frozenset(str(k) for t in rules.triggers if (d := defs.get(str(t.id))) is not None and d.kind == "clock"
                     for k in t.outcome.lines if o.line_kinds.get(str(k)) == "story")
