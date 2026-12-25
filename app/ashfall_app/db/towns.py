"""The new game's save rows, one for an account, in the caller's transaction. What is in `state` is saves/towns/'s to read. Nobody holds
a row while they work: `replace` writes only over the row that was read, which `rev` tells."""
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import CTE, Connection, select, update
from sqlalchemy.dialects.postgresql import insert

from .tables import town_said, towns


@dataclass(frozen=True)
class Written:
    state: str
    actions: int
    game_time: int


@dataclass(frozen=True)
class TownRow:
    rev: int
    """Moves with every write, an action or not."""
    state: str
    started_at: datetime


def town(conn: Connection, account_id: int) -> TownRow | None:
    row = conn.execute(select(towns.c.rev, towns.c.state, towns.c.started_at)
                       .where(towns.c.account_id == account_id)).one_or_none()
    return None if row is None else TownRow(int(row.rev), str(row.state), row.started_at)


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


def replace(conn: Connection, account_id: int, rev: int, new: Written, now: datetime, visit: CTE | None = None) -> bool:
    """False: the row isn't the one that was read as `rev`, and the town is as it was. `visit` is a write that rides the same statement
    (reminders.visit), whichever it answers."""
    q = update(towns).where(towns.c.account_id == account_id, towns.c.rev == rev).values(rev=rev + 1, written_at=now, **vars(new))
    return conn.execute(q if visit is None else q.add_cte(visit)).rowcount == 1


def keep(conn: Connection, account_id: int, lines: list[tuple[int, str]]) -> None:
    """Adds each to its day's page, after what is there. What each holds is saves/towns/'s to read."""
    conn.execute(insert(town_said), [{"account_id": account_id, "day": day, "line": line} for day, line in lines])


def said_on(conn: Connection, account_id: int, day: int) -> list[str]:
    return [str(r.line) for r in conn.execute(select(town_said.c.line).where(
        town_said.c.account_id == account_id, town_said.c.day == day).order_by(town_said.c.id))]
