"""The story notice's rows (docs/design/reminders.md, "The story notice"): the devices that take it with the account's
latest live save, and the claim that sends one notice per absence. Read and written in the caller's transaction."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Connection, and_, or_, select, update

from .reminders import Target
from .tables import reminder_devices as rd
from .tables import saves


@dataclass(frozen=True)
class Taker:
    """A device that takes the story notice, its window, its last visit and last notice, and the account's most
    recently written live save (None: the account has none)."""

    target: Target
    account_id: int
    tz: str
    send_from_hour: int
    send_until_hour: int
    visited_at: datetime
    sent_at: datetime | None
    save_id: int | None


def takers(conn: Connection) -> list[Taker]:
    latest = (select(saves.c.account_id, saves.c.id).where(saves.c.deleted_at.is_(None))
              .distinct(saves.c.account_id).order_by(saves.c.account_id, saves.c.updated_at.desc(), saves.c.id.desc())
              .subquery())
    q = (select(rd.c.id, rd.c.endpoint, rd.c.p256dh, rd.c.auth, rd.c.account_id, rd.c.tz, rd.c.send_from_hour,
                rd.c.send_until_hour, rd.c.visited_at, rd.c.story_sent_at, latest.c.id.label("save_id"))
         .select_from(rd.outerjoin(latest, latest.c.account_id == rd.c.account_id))
         .where(rd.c.story).order_by(rd.c.id))
    return [Taker(Target(r.id, r.endpoint, r.p256dh, r.auth), r.account_id, r.tz, r.send_from_hour, r.send_until_hour,
                  r.visited_at, r.story_sent_at, r.save_id) for r in conn.execute(q)]


def claim(conn: Connection, device_id: int, visited_at: datetime, now: datetime) -> bool:
    """Marks the device's story notice sent for the absence after the visit `visited_at`; True only for the caller that
    did. Another job's claim, or a visit since, leaves nothing to mark. Commit before sending, so a crash loses a notice
    and never doubles one."""
    won = conn.execute(update(rd).where(and_(
        rd.c.id == device_id, rd.c.visited_at == visited_at, rd.c.story,
        or_(rd.c.story_sent_at.is_(None), rd.c.story_sent_at < rd.c.visited_at))
    ).values(story_sent_at=now).returning(rd.c.id)).first()
    return won is not None
