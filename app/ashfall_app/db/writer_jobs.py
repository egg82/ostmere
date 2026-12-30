"""The writer's queued jobs and written lines in Postgres (stored/writer_tables.py). A return queues its
jobs inside the presentation write's own statement (`queued`, a CTE), so queueing adds no round trip to the request;
the jobs worker claims them by deleting them (`claim`), so a job runs once even with a worker at each site, and one
lost with its worker is answered by the page's own line, as a job over the budget is."""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import cache
from typing import Any

from sqlalchemy import (
    ARRAY, BigInteger, CTE, Connection, Integer, Label, Text, bindparam, func, literal_column, select,
)
from sqlalchemy.dialects.postgresql import aggregate_order_by, insert

from .stored.writer_tables import writer_jobs, writer_lines
from .tables import save_lines, saves

DAY_S = 86400
ARRIVAL = "arrival"
"""The writer's kind (writer/kinds.json) a return queues, one job per day people came on."""


@dataclass(frozen=True)
class Claimed:
    save_id: int
    kind: str
    day: int
    returning: int


@dataclass(frozen=True)
class WrittenRecord:
    kind: str
    day: int
    count: int
    text: str


def queued(save_id: int, kind: str, keys: Sequence[str], visits: Sequence[tuple[int, int]], returning: int) -> CTE:
    """An insert, as a CTE for the caller's statement, of one `kind` job per game day on which the save logged a line
    carrying one of `keys` at a second after a visit's `left` and up to its `back`. A day already queued is left as
    it is: the worker reads the day's lines when it runs the job."""
    return _queued().params(q_save=save_id, q_kind=kind, q_keys=list(keys), q_left=[v[0] for v in visits],
                            q_back=[v[1] for v in visits], q_returning=returning)


@cache
def _queued() -> CTE:
    ln = save_lines.c
    visits = func.unnest(bindparam("q_left", type_=ARRAY(BigInteger)), bindparam("q_back", type_=ARRAY(BigInteger))
                         ).table_valued("left", "back").render_derived()
    days = select((ln.at // DAY_S).label("day")).where(
        ln.save_id == bindparam("q_save", type_=BigInteger), ln.key == func.any(bindparam("q_keys", type_=ARRAY(Text))),
        ln.at > visits.c.left, ln.at <= visits.c.back).distinct().subquery("days")
    ins = insert(writer_jobs).from_select(
        ["save_id", "kind", "day", "returning"],
        select(bindparam("q_save", type_=BigInteger), bindparam("q_kind", type_=Text), days.c.day,
               bindparam("q_returning", type_=Integer)))
    return ins.on_conflict_do_nothing(index_elements=["save_id", "kind", "day"]).returning(writer_jobs.c.id
                                                                                         ).cte("queued")


def claim(conn: Connection, limit: int) -> list[Claimed]:
    """Up to `limit` queued jobs, oldest first, deleted as they are read: jobs another worker holds are skipped."""
    j = writer_jobs.c
    mine = select(j.id).order_by(j.id).limit(limit).with_for_update(skip_locked=True).scalar_subquery()
    rows = conn.execute(writer_jobs.delete().where(j.id.in_(mine))
                        .returning(j.id, j.save_id, j.kind, j.day, j.returning)).all()
    return [Claimed(r.save_id, r.kind, r.day, r.returning) for r in sorted(rows, key=lambda r: r.id)]


def day_keys(conn: Connection, save_id: int, day: int, keys: Sequence[str]) -> list[str]:
    """The keys of the save's lines on game `day` that carry one of `keys`, in the order logged."""
    ln = save_lines.c
    rows = conn.execute(select(ln.key).where(ln.save_id == save_id, ln.key.in_(keys), ln.at >= day * DAY_S,
                                             ln.at < (day + 1) * DAY_S).order_by(ln.n)).scalars()
    return list(rows)


def keep_lines(conn: Connection, save_id: int, lines: Sequence[WrittenRecord]) -> int:
    """Stores each line for the save, replacing the one its kind and day had; none when the save is gone. The lines
    stored."""
    if not lines:
        return 0
    rows = [{"save_id": save_id, "kind": w.kind, "day": w.day, "count": w.count, "text": w.text} for w in lines]
    live = select(saves.c.id).where(saves.c.id == save_id)
    if conn.execute(live).first() is None:
        return 0
    ins = insert(writer_lines).values(rows)
    conn.execute(ins.on_conflict_do_update(index_elements=["save_id", "kind", "day"],
                                           set_={"count": ins.excluded.count, "text": ins.excluded.text}))
    return len(rows)


def _written_column() -> Label[Any]:
    """The written lines of the save a statement over `saves` reads, as JSON [kind, day, count, text], by day."""
    w = writer_lines.c
    return select(func.coalesce(func.json_agg(aggregate_order_by(func.json_build_array(w.kind, w.day, w.count, w.text),
                                                                 w.kind, w.day)), literal_column("'[]'::json"))
                  ).where(w.save_id == saves.c.id).scalar_subquery().label("w_written")


WRITTEN = _written_column()


def from_json(found: Sequence[Sequence[Any]]) -> list[WrittenRecord]:
    return [WrittenRecord(str(k), int(d), int(c), str(t)) for k, d, c, t in found]


def written(conn: Connection, save_id: int) -> list[WrittenRecord]:
    """The save's written lines, by kind and day: `WRITTEN` read on its own."""
    found = conn.execute(select(WRITTEN).select_from(saves).where(saves.c.id == save_id)).scalar_one_or_none()
    return from_json(found or [])
