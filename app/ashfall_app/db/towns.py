"""The new game's save rows, one for an account, in the caller's transaction. What is in `state` is saves/towns/'s to read. Nobody holds
a row while they work: a write goes only over the row that was read, which `rev` tells."""
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import ARRAY, CTE, Connection, Integer, Text, and_, exists, func, literal, or_, select, true, update
from sqlalchemy.dialects.postgresql import insert

from . import reminders, tries
from .stored import town_news
from .tables import reminder_devices, town_said, towns


@dataclass(frozen=True)
class Written:
    state: str
    actions: int
    game_time: int


@dataclass(frozen=True)
class TownRow:
    rev: int
    """Moves with every write of a request, an action or not."""
    state: str
    started_at: datetime
    written_at: datetime
    """When a request last wrote it."""


def town(conn: Connection, account_id: int) -> TownRow | None:
    row = conn.execute(select(towns.c.rev, towns.c.state, towns.c.started_at, towns.c.written_at)
                       .where(towns.c.account_id == account_id)).one_or_none()
    return None if row is None else TownRow(int(row.rev), str(row.state), row.started_at, row.written_at)


def behind(conn: Connection, now: datetime, behind_s: int, quiet: timedelta) -> list[tuple[int, int]]:
    """The accounts whose towns are over `behind_s` game seconds behind their clocks, or behind at all where a device takes a notice of
    what comes about, and that no request has written within `quiet`, each with how far behind it is, the furthest first."""
    late = func.extract("epoch", literal(now) - towns.c.started_at) - towns.c.game_time
    notices = exists().where(reminder_devices.c.account_id == towns.c.account_id, town_news.ANY_ON)
    found = conn.execute(select(towns.c.account_id, late.label("late")).where(or_(late > behind_s, and_(late > 0, notices)), towns.c.written_at < now - quiet)
                         .order_by(late.desc(), towns.c.account_id))
    return [(int(r.account_id), int(r.late)) for r in found]


def kept_towns(conn: Connection, batch: int) -> Iterator[tuple[int, str]]:
    """Each town's account and `state`, in account order, read `batch` rows at a time."""
    after = 0
    while True:
        found = conn.execute(select(towns.c.account_id, towns.c.state).where(towns.c.account_id > after)
                             .order_by(towns.c.account_id).limit(batch)).all()
        yield from ((int(r.account_id), str(r.state)) for r in found)
        if len(found) < batch:
            return
        after = int(found[-1].account_id)


def begin(conn: Connection, account_id: int, new: Written, now: datetime) -> bool:
    """False: the account has a town already, and it is as it was."""
    made = conn.execute(insert(towns).values(account_id=account_id, rev=0, started_at=now, written_at=now, **vars(new))
                        .on_conflict_do_nothing(index_elements=[towns.c.account_id]).returning(towns.c.account_id))
    return made.first() is not None


@dataclass(frozen=True)
class Landed:
    stored: bool
    """False: nothing of it was, and the town is as it was."""
    full: tuple[tries.Reading, ...] | None = None
    """The windows of the try that had no room, which is why it wasn't stored. None: the row wasn't the one that was read as `rev`."""


def land(conn: Connection, account_id: int, rev: int, new: Written, now: datetime, *, quiet: bool = False, visited: bool = False,
         lines: Sequence[tuple[int, str]] = (), asked: tries.Asked | None = None) -> Landed:
    """A request's whole write, as one statement: the town over the row that was read as `rev`, and if that is stored, what goes with
    it. `lines`: each added to its day's page, after what is there. `visited`: the stamp of reminders.visit, and the town's news
    is cleared; without it the news is carried over. `asked`: a try that must have room, or nothing is stored. `quiet`: time alone has
    moved, and `rev` stays, as in `play_on`.

    The tries are counted in the statement's snapshot with no lock held first, and still none is missed: whatever adds one for this
    town moves its `rev` in the same statement, so one that lands in between makes this one lose."""
    mine = (towns.c.account_id == account_id, towns.c.rev == rev)
    q = update(towns).where(*mine).values(rev=rev if quiet else rev + 1, written_at=now, **vars(new))
    counted, room = tries.counting(len(asked.windows)) if asked is not None else (None, true())
    if counted is not None:
        q = q.where(select(counted).where(room).exists())
    moved = q.returning(towns.c.account_id).cte("moved")
    stored = select(moved).exists()
    along = [_said(moved, lines)] if lines else []
    along += ([reminders.visit(account_id, now, stored), town_news.cleared(account_id, stored)] if visited
              else [town_news.carried(account_id, now, stored)])
    if counted is None:
        return Landed(bool(conn.execute(select(stored).add_cte(*along)).scalar_one()))
    assert asked is not None
    along += tries.counted_in(stored, stored)
    found = conn.execute(select(counted, stored.label("stored"), select(towns.c.rev).where(*mine).exists().label("mine"), room.label("room"))
                         .add_cte(*along), tries.bound(asked, now)).one()
    return Landed(found.stored, tries.readings(found, len(asked.windows)) if found.mine and not found.room else None)


def _said(moved: CTE, lines: Sequence[tuple[int, str]]) -> CTE:
    """The lines, added in their order for the account that `moved` holds, if it holds one."""
    each = func.unnest(literal([day for day, _ in lines], ARRAY(Integer)), literal([line for _, line in lines], ARRAY(Text))
                       ).table_valued("day", "line", with_ordinality="nth", name="each").render_derived()
    return insert(town_said).from_select(["account_id", "day", "line"], select(moved.c.account_id, each.c.day, each.c.line)
                                         .join_from(moved, each, true()).order_by(each.c.nth)).returning(town_said.c.id).cte("said")


def play_on(conn: Connection, account_id: int, rev: int, written_at: datetime, new: Written) -> bool:
    """A town that time alone has moved (saves/towns/ahead.py), over the row that was read. `rev` and `written_at` stay: a request
    that read the row before this has nothing to do again, since what it works out holds either way. False: a request has written."""
    q = update(towns).where(towns.c.account_id == account_id, towns.c.rev == rev, towns.c.written_at == written_at).values(**vars(new))
    return conn.execute(q).rowcount == 1


def said_on(conn: Connection, account_id: int, day: int) -> list[str]:
    return [str(r.line) for r in conn.execute(select(town_said.c.line).where(
        town_said.c.account_id == account_id, town_said.c.day == day).order_by(town_said.c.id))]
