"""A step's write as one statement, so the save's row lock is held over one round trip for it rather than five to eight:
the save's row, the lines the step added, the journal days it composed, for a decision its log entry (older entries
pruned) and the day's snapshot (older days pruned), and the recent decisions the step's repeats are counted from. The
parts are data-modifying CTEs of one SELECT, built once per shape with bound parameters (SQLAlchemy keys and compiles a construct once and reuses it);
they share one snapshot, so what is read of the log is the log as it stands before the statement, plus the
entry it adds, less what it prunes. What is written when, and what is pruned, is saves/ (write.py); this module only
writes."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from functools import cache
from typing import Any, NamedTuple

from sqlalchemy import (
    ARRAY, BigInteger, CTE, ColumnElement, Connection, Integer, Select, Text, and_, bindparam, case, column, delete,
    exists, func, insert, literal_column, or_, select, union_all,
)
from sqlalchemy.dialects.postgresql import JSONB, aggregate_order_by, insert as pg_insert

from .journal import DAY_S
from .savewrite import WRITING, writing
from ..saves import LISTED, DecisionRecord, Listed, VisitTap, Written, as_listed
from ..tables import save_decisions, save_journal, save_lines, save_snapshots, saves


@dataclass(frozen=True)
class JournalDay:
    """What a step stores of a day: for a day the save does not hold, the day (its notes in page order, each {subject,
    slot, key} and a fold note's count, its gap and its marks); for a day still being written, what it adds, the notes and marks to append and
    the gap if it broke off. `through`: the save time it is composed through."""

    day: int
    notes: Sequence[Mapping[str, str | int]]
    gap: str | None
    marks: list[str]
    through: int


@dataclass(frozen=True)
class Visits:
    """How the latest visits are read: the most game seconds between two decisions of one visit, and how many visits."""

    gap_s: int
    count: int


class Read(NamedTuple):
    """The repeats' reads: the logged decisions of each kind asked for, and the taps of the latest visits."""

    recent: list[DecisionRecord]
    visit_taps: list[VisitTap]


@dataclass(frozen=True)
class Log:
    """What a decision adds to the save's history: its log entry, and the day's snapshot, each with what is pruned."""

    entry: DecisionRecord
    wall_from: datetime
    """Log entries made before this wall time go."""
    day: int
    """The UTC day whose snapshot the step takes, unless the save has one."""
    day_from: int
    """When the snapshot was taken, snapshots of earlier days than this go."""


def write_step(conn: Connection, save_id: int, now: datetime, w: Written, lines: Sequence[tuple[int, str]],
               log: Log | None, since: Mapping[str, int] | None,
               days: Sequence[JournalDay] = (), visits: Visits | None = None) -> tuple[Listed, Read]:
    """The save as written, and its logged decisions of each kind in `since` made at or after its game time (none
    without `since`), the step's own entry among them, and the taps of its latest `visits` (none without). A day of `days` the save already holds is extended while it is
    still being written (its `through` before its end), and otherwise left as it is."""
    params = writing(save_id, now, w) | {"line_at": [at for at, _ in lines], "line_key": [key for _, key in lines],
                                         "save_id": save_id,
                                         "j_days": [{"day": d.day, "notes": d.notes, "gap": d.gap, "marks": d.marks,
                                                     "through": d.through} for d in days]}
    if log is not None:
        d = log.entry
        params |= {"now": now, "l_n": d.n, "l_at": d.at, "l_kind": d.kind, "l_verb": d.verb, "l_digest": d.rules_digest,
                   "l_context": d.context, "wall_from": log.wall_from, "day": log.day, "day_from": log.day_from}
    params |= _read_params(since, visits)
    row = conn.execute(_statement(log is not None, None if since is None else len(since), bool(days),
                                  visits is not None), params).one()
    return as_listed(row), _read(row)


def repeat_reads(conn: Connection, save_id: int, since: Mapping[str, int], visits: Visits) -> Read:
    """What a write reads for the repeats, with nothing written: the same read, in one statement."""
    params = {"save_id": save_id} | _read_params(since, visits)
    row = conn.execute(_reading(len(since)), params).one()
    return _read(row)


@cache
def _reading(kinds: int) -> Select[Any]:
    return select(_recent(kinds, None, False).label("recent"), _visit_taps(None, False).label("taps"))


def _read_params(since: Mapping[str, int] | None, visits: Visits | None) -> dict[str, Any]:
    params: dict[str, Any] = {}
    for i, (kind, at) in enumerate(since.items() if since is not None else ()):
        params |= {f"s_kind{i}": kind, f"s_at{i}": at}
    if visits is not None:
        params |= {"v_gap": visits.gap_s, "v_count": visits.count}
    return params


def _read(row: Any) -> Read:
    return Read([DecisionRecord(**d) for d in row.recent or ()],
                [VisitTap(**t) for t in row.taps or ()])


@cache
def _statement(logged: bool, kinds: int | None, journaled: bool, visited: bool) -> Select[Any]:
    """`write_step`'s statement for a step that logs a decision or not, reads `kinds` kinds of recent decisions and the
    latest visits' taps (or not), and stores journal days or not."""
    upd = WRITING.returning(*LISTED, saves.c.state).cte("upd")
    parts = [_lines(), *([_journal()] if journaled else [])]
    entry: CTE | None = None
    if logged:
        entry, more = _logged(upd)
        parts += [entry, *more]
    recent: ColumnElement[Any] = literal_column("NULL") if kinds is None else _recent(kinds, entry, logged)
    taps: ColumnElement[Any] = _visit_taps(entry, logged) if visited else literal_column("NULL")
    return select(*(upd.c[c.name] for c in LISTED), recent.label("recent"), taps.label("taps")
                  ).select_from(upd).add_cte(*parts)


def _lines() -> CTE:
    """The lines (the arrays `line_at` and `line_key`, possibly empty), numbered on from the save's last."""
    given = func.unnest(bindparam("line_at", type_=ARRAY(BigInteger)), bindparam("line_key", type_=ARRAY(Text))
                        ).table_valued("at", "key", with_ordinality="i").render_derived()
    last = select(func.coalesce(func.max(save_lines.c.n), -1)).where(
        save_lines.c.save_id == bindparam("save_id", type_=BigInteger)).scalar_subquery()
    return insert(save_lines).from_select(
        ["save_id", "n", "at", "key"],
        select(bindparam("save_id", type_=BigInteger), last + given.c.i, given.c.at, given.c.key),
    ).returning(save_lines.c.n).cte("lines")


def _journal() -> CTE:
    """The days (`j_days`, a JSON array of {day, notes, gap, marks, through}): a day the save does not hold is inserted;
    one it holds that is still being written has the notes and marks appended, its gap set if it had none, and its
    `through` moved on; any other is left as it is. Nothing stored is removed or rewritten."""
    given = func.jsonb_to_recordset(bindparam("j_days", type_=JSONB)).table_valued(
        column("day", Integer), column("notes", JSONB), column("gap", Text), column("marks", JSONB),
        column("through", BigInteger),
    ).render_derived(with_types=True)
    ins = pg_insert(save_journal).from_select(
        ["save_id", "day", "notes", "gap", "marks", "through"],
        select(bindparam("save_id", type_=BigInteger), given.c.day, given.c.notes, given.c.gap, given.c.marks,
               given.c.through),
    )
    t, new = save_journal.c, ins.excluded
    return ins.on_conflict_do_update(
        index_elements=["save_id", "day"],
        set_={"notes": t.notes.op("||")(new.notes), "marks": t.marks.op("||")(new.marks),
              "gap": func.coalesce(t.gap, new.gap), "through": new.through},
        where=t.through < (t.day + 1) * DAY_S,
    ).returning(save_journal.c.day).cte("journaled")


def _logged(upd: CTE) -> tuple[CTE, list[CTE]]:
    """The entry's insert (its CTE, which the recent read joins) and the pruning and snapshot statements."""
    c = save_decisions.c
    save = bindparam("save_id", type_=BigInteger)
    entry = insert(save_decisions).values(
        save_id=save, n=bindparam("l_n", type_=c.n.type), at=bindparam("l_at", type_=c.at.type),
        wall=bindparam("now", type_=c.wall.type), kind=bindparam("l_kind", type_=c.kind.type),
        verb=bindparam("l_verb", type_=c.verb.type), rules_digest=bindparam("l_digest", type_=c.rules_digest.type),
        context=bindparam("l_context", type_=c.context.type),
    ).returning(c.n, c.at, c.kind, c.verb, c.rules_digest, c.context).cte("entry")
    wall_from = bindparam("wall_from", type_=c.wall.type)
    pruned = delete(save_decisions).where(c.save_id == save, c.wall < wall_from).returning(c.n).cte("pruned")
    day = bindparam("day", type_=Integer)
    taken = exists().where(save_snapshots.c.save_id == save, save_snapshots.c.day == day)
    snapped = pg_insert(save_snapshots).from_select(
        ["save_id", "day", "state", "rules_digest", "decisions"],
        select(upd.c.id, day, upd.c.state, bindparam("l_digest", type_=Text), bindparam("l_n", type_=Integer))
        .where(~taken)).on_conflict_do_nothing(index_elements=["save_id", "day"]).returning(save_snapshots.c.day
                                                                                          ).cte("snapped")
    s = save_snapshots.c
    unsnapped = delete(save_snapshots).where(s.save_id == save, s.day < bindparam("day_from", type_=Integer),
                                             exists().where(snapped.c.day.is_not(None))
                                             ).returning(s.day).cte("unsnapped")
    return entry, [pruned, snapped, unsnapped]


def _recent(kinds: int, entry: CTE | None, logged: bool) -> ColumnElement[Any]:
    """The matching logged decisions, in order, as a JSON array: those stored and not pruned, then the entry."""
    c = save_decisions.c

    def matching(t: Any) -> ColumnElement[bool]:
        return or_(*(and_(t.kind == bindparam(f"s_kind{i}", type_=Text), t.at >= bindparam(f"s_at{i}", type_=BigInteger))
                     for i in range(kinds)))
    stored = select(c.n, c.at, c.kind, c.verb, c.rules_digest, c.context).where(
        c.save_id == bindparam("save_id", type_=BigInteger), matching(c))
    if logged:
        stored = stored.where(c.wall >= bindparam("wall_from", type_=c.wall.type))
    found = stored if entry is None else union_all(
        stored, select(entry.c.n, entry.c.at, entry.c.kind, entry.c.verb, entry.c.rules_digest, entry.c.context)
        .where(matching(entry.c)))
    u = found.subquery("found")
    one = func.json_build_object("n", u.c.n, "at", u.c.at, "kind", u.c.kind, "verb", u.c.verb,
                                 "rules_digest", u.c.rules_digest, "context", u.c.context)
    every = func.coalesce(func.json_agg(aggregate_order_by(one, u.c.n)), literal_column("'[]'::json"))
    return select(every).select_from(u).scalar_subquery()


def _visit_taps(entry: CTE | None, logged: bool) -> ColumnElement[Any]:
    """The tap_card decisions of the save's latest `v_count` visits, each distinct tap once with its first game time, as a
    JSON array of {visit, verb, context, at}.
    A visit is a run of decisions of any kind whose game times are no more than `v_gap` apart, read over the stored
    log as `_recent` reads it, then the entry; visit 0 is the newest."""
    c = save_decisions.c
    stored = select(c.n, c.at, c.kind, c.verb, c.context).where(c.save_id == bindparam("save_id", type_=BigInteger))
    if logged:
        stored = stored.where(c.wall >= bindparam("wall_from", type_=c.wall.type))
    found = stored if entry is None else union_all(
        stored, select(entry.c.n, entry.c.at, entry.c.kind, entry.c.verb, entry.c.context))
    u = found.subquery("every")
    newest_first = u.c.n.desc()
    breaks = select(u, case((func.lag(u.c.at).over(order_by=newest_first) - u.c.at > bindparam("v_gap", type_=BigInteger),
                             1), else_=0).label("starts")).subquery("breaks")
    counted = select(breaks, func.sum(breaks.c.starts).over(order_by=breaks.c.n.desc()).label("visit")).subquery("counted")
    taps = select(counted.c.visit, counted.c.verb, counted.c.context, func.min(counted.c.at).label("at")).where(
        counted.c.kind == "tap_card", counted.c.visit < bindparam("v_count", type_=Integer)
    ).group_by(counted.c.visit, counted.c.verb, counted.c.context).subquery("taps")
    one = func.json_build_object("visit", taps.c.visit, "verb", taps.c.verb, "context", taps.c.context, "at", taps.c.at)
    return select(func.coalesce(func.json_agg(one), literal_column("'[]'::json"))).select_from(taps).scalar_subquery()
