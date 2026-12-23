"""The new game's save rows, one for an account, in the caller's transaction. What is in `state` is saves/towns/'s to read. Nobody holds
a row while they work: `replace` writes only over the row that was read, which `rev` tells."""
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Connection, select, update
from sqlalchemy.dialects.postgresql import insert

from .tables import towns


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


def begin(conn: Connection, account_id: int, new: Written, now: datetime) -> bool:
    """False: the account has a town already, and it is as it was."""
    made = conn.execute(insert(towns).values(account_id=account_id, rev=0, started_at=now, written_at=now, **vars(new))
                        .on_conflict_do_nothing(index_elements=[towns.c.account_id]).returning(towns.c.account_id))
    return made.first() is not None


def replace(conn: Connection, account_id: int, rev: int, new: Written, now: datetime) -> bool:
    """False: the row isn't the one that was read as `rev`, and nothing was written."""
    done = conn.execute(update(towns).where(towns.c.account_id == account_id, towns.c.rev == rev)
                        .values(rev=rev + 1, written_at=now, **vars(new)))
    return done.rowcount == 1
