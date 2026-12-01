"""When the first story moment the player has not seen landed (docs/design/reminders.md, "The story notice").

A story moment is the landing of what the wait line's countdown counts down to ("something new in X") when that brings
the player something to read or see: a trigger whose wait is the clock alone (rules/goals.py, kind `clock`) and whose
outcome tells a log line or unlocks a card, skill, feature, offer or person. Some countdowns end on an internal or
time-of-day change with neither; those are not moments. While the player is away the reminders job keeps their save's
catch-up ahead (saves/ahead.py); a trigger fired in it and not in the save as written landed after the last write, so the
player has not seen it. A kept catch-up that no longer fits the row (a decision or write since) says nothing."""

import logging
from datetime import datetime, timedelta

from sqlalchemy import Connection

from .. import engine as e
from .. import logs
from ..db import saves as rows
from ..db.stored import ahead as kept_rows
from ..rules.goals import goal_defs
from ..rules.schema import Opening
from .ahead import base_of
from .builds.load import load
from .interface import Ruleset, Unavailable

_log = logging.getLogger("ashfall.saves")

SHOWN = frozenset({e.UnlockKind.CARD, e.UnlockKind.SKILL, e.UnlockKind.FEATURE, e.UnlockKind.OFFER,
                   e.UnlockKind.JOINED})
"""The unlock kinds that put something on the player's screen; the others (a standing action, a store, a chip, a journal
page) are the game's own bookkeeping."""


def moment_triggers(o: Opening, rules: e.Rules) -> frozenset[int]:
    """The positions in `rules.triggers` of the clock-goal triggers whose landing shows the player something."""
    defs = goal_defs(o, rules)
    return frozenset(i for i, t in enumerate(rules.triggers)
                     if (d := defs.get(str(t.id))) is not None and d.kind == "clock"
                     and (t.outcome.lines or any(u.kind in SHOWN for u in t.outcome.unlocks)))


def first_moment(conn: Connection, save_id: int, account_id: int, rs: Ruleset,
                 triggers: frozenset[int]) -> datetime | None:
    """When the save's kept catch-up reached a moment trigger that the save as written has not fired, or None. The time
    is how far the catch-up had got, which is when the landing was found."""
    row, rec = rows.save(conn, save_id, account_id), kept_rows.kept(conn, save_id)
    if (row is None or rec is None or rec.base != base_of(row) or rec.game_time <= row.game_time
            or rec.rules_digest != rs.digest):
        return None
    try:
        before, after = load(row, rs).save.fired, e.decode(rec.state, rs.rules).fired
    except (Unavailable, e.StateFormatError):
        logs.warning(_log, "story.ahead_unreadable", save=save_id)
        return None
    if any(i < len(after) and after[i] and not (i < len(before) and before[i]) for i in triggers):
        return row.started_at + timedelta(seconds=rec.game_time)
    return None
