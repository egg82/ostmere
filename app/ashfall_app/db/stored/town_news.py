"""What came about in a town since its player's last visit (tables.town_news), and the devices that take a notice of it, in the caller's
transaction. saves/towns/ahead.py notes it, a visit clears it (db/towns.py `land`), and reminders/five.py sends by it."""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from itertools import groupby

from sqlalchemy import CTE, ColumnElement, Connection, RowMapping, and_, delete, or_, select, update
from sqlalchemy.dialects.postgresql import insert

from ..tables import reminder_devices as rd
from ..tables import town_news as news
from ..tables import towns

KINDS: Mapping[str, frozenset[str]] = {
    "story": frozenset({"story"}), "trip": frozenset({"trip"}), "project": frozenset({"project"}), "hands": frozenset({"hands"}),
    "needs": frozenset({"cold", "hungry"})}
"""Each kind of notice, in the order in which one speaks for all that are due, and what in a town it is for."""

_ON = {"story": rd.c.story, "trip": rd.c.trip, "project": rd.c.project, "hands": rd.c.hands_free, "needs": rd.c.needs}
ANY_ON = or_(*_ON.values())


def wanted(conn: Connection, account_id: int) -> frozenset[str]:
    """What the account's devices take a notice of."""
    rows = conn.execute(select(*(c.label(k) for k, c in _ON.items())).where(rd.c.account_id == account_id, ANY_ON)).mappings().all()
    return frozenset[str]().union(*(KINDS[k] for row in rows for k, on in row.items() if on))


def noted(conn: Connection, account_id: int, visit: datetime) -> frozenset[str]:
    """What has come about since the town was written at `visit`."""
    return frozenset(conn.execute(select(news.c.what).where(news.c.account_id == account_id, news.c.visit == visit)).scalars())


def note(conn: Connection, account_id: int, visit: datetime, now: datetime, came: Iterable[str], over: Iterable[str]) -> None:
    """Adds what `came` about, and takes away what is `over`. The caller holds the town's row, as written at `visit`. One that is there
    already keeps its time, unless it is from before that."""
    if gone := sorted(over):
        conn.execute(delete(news).where(news.c.account_id == account_id, news.c.what.in_(gone)))
    if new := sorted(came):
        q = insert(news).values([{"account_id": account_id, "what": what, "visit": visit, "at": now} for what in new])
        conn.execute(q.on_conflict_do_update(index_elements=[news.c.account_id, news.c.what], where=news.c.visit != q.excluded.visit,
                                             set_={"visit": q.excluded.visit, "at": q.excluded.at}))


def cleared(account_id: int, stored: ColumnElement[bool]) -> CTE:
    """The player is here: rides the statement that writes the town, and does nothing unless that is `stored`. A row that
    a keep-ahead commits while that statement waits for it isn't seen by this, and is over all the same, since the town's written_at has
    moved."""
    return delete(news).where(news.c.account_id == account_id, stored).returning(news.c.what).cte("cleared")


def carried(account_id: int, now: datetime, stored: ColumnElement[bool]) -> CTE:
    """The town is written at `now` and that is no visit: what came about since the last one still counts. Rides as `cleared`
    does, so `written_at` is read here as it was before the write."""
    return update(news).where(news.c.account_id == account_id, towns.c.account_id == account_id, news.c.visit == towns.c.written_at, stored
                              ).values(visit=now).returning(news.c.what).cte("carried")


@dataclass(frozen=True)
class Taker:
    """A device with any of the five on whose town has news since its visit."""

    id: int
    account_id: int
    endpoint: str
    p256dh: str
    auth: str
    tz: str
    send_from_hour: int
    send_until_hour: int
    visited_at: datetime
    last_sent_at: datetime | None
    on: frozenset[str]
    news: frozenset[str]
    told: frozenset[str]
    """The kinds that the last notices named or stood for, those of one absence together."""
    told_at: datetime | None


def takers(conn: Connection, device_id: int | None = None) -> list[Taker]:
    """All of them, or the one, which is then held to the end of the transaction."""
    q = (select(rd, news.c.what).join(towns, towns.c.account_id == rd.c.account_id)
         .join(news, and_(news.c.account_id == rd.c.account_id, news.c.visit == towns.c.written_at, news.c.at > rd.c.visited_at))
         .where(ANY_ON).order_by(rd.c.id))
    if device_id is not None:
        q = q.where(rd.c.id == device_id).with_for_update(of=rd)
    return [_taker(list(rows)) for _, rows in groupby(conn.execute(q).mappings(), key=lambda r: r["id"])]


def _taker(rows: list[RowMapping]) -> Taker:
    r = rows[0]
    return Taker(r["id"], r["account_id"], r["endpoint"], r["p256dh"], r["auth"], r["tz"], r["send_from_hour"], r["send_until_hour"],
                 r["visited_at"], r["last_sent_at"], frozenset(k for k, c in _ON.items() if r[c.name]), frozenset(r["what"] for r in rows),
                 frozenset(r["told"]), r["told_at"])


def tell(conn: Connection, device_id: int, told: Iterable[str], now: datetime) -> None:
    """Commit before sending, so that a crash loses a notice and never doubles one."""
    conn.execute(update(rd).where(rd.c.id == device_id).values(told=sorted(told), told_at=now))
