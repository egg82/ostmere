"""The notices of what came about in a town since its player's last visit (docs/design/reminders.md, "The five kinds"), sent by the
reminders job before the absence reminder. All that a device is due at one moment makes one notice, with the line of the first in the
order of KINDS. Each kind goes at most once in an absence. The devices are read, and then each is read again as it is claimed, so what
has passed or was seen meanwhile isn't told. Every number of the run is on its last line."""
import logging
import time
from collections import Counter
from datetime import datetime

from sqlalchemy import Engine

from .. import logs
from ..clock import Clock
from ..db import reminders as store
from ..db.stored import town_news as rows
from .deliver import deliver
from .due import APART, open_now, spaced
from .sender import Sender
from .words import five_payload

log = logging.getLogger("ashfall.reminders")


def due_kinds(d: rows.Taker, now: datetime) -> list[str]:
    """The stamp of a visit may be VISIT_EVERY older than when the player left, and nobody hears within APART of leaving."""
    if now < d.visited_at + store.VISIT_EVERY + APART or not spaced(now, d.told_at, d.last_sent_at):
        return []
    if not open_now(now, d.tz, d.send_from_hour, d.send_until_hour):
        return []
    return [kind for kind, of in rows.KINDS.items() if kind in d.on and of & d.news and kind not in _told(d)]


def _told(d: rows.Taker) -> frozenset[str]:
    """The kinds that have gone since the visit."""
    return d.told if d.told_at is not None and d.told_at >= d.visited_at else frozenset()


def _claimed(engine: Engine, device_id: int, now: datetime) -> tuple[rows.Taker, list[str]] | None:
    with engine.begin() as conn:
        for d in rows.takers(conn, device_id):
            if kinds := due_kinds(d, now):
                rows.tell(conn, d.id, _told(d).union(kinds), now)
                return d, kinds
    return None


def run_five(engine: Engine, sender: Sender, clock: Clock) -> None:
    started, now = time.perf_counter(), clock()
    logs.info(log, "reminders.five_start")
    with engine.connect() as conn:
        found = rows.takers(conn)
    went, told = Counter[str](), Counter[str]()
    for device_id in [d.id for d in found if due_kinds(d, now)]:
        if (claimed := _claimed(engine, device_id, now)) is None:
            continue
        d, kinds = claimed
        told.update(kinds)
        went[deliver(engine, sender, store.Target(d.id, d.endpoint, d.p256dh, d.auth), five_payload(kinds[0], d.account_id, d.visited_at),
                     kinds[0])] += 1
    logs.info(log, "reminders.five", with_news=len(found), notices=went.total(), sent=went["ok"], gone=went["gone"], failed=went["error"],
              **{kind: told[kind] for kind in rows.KINDS}, ms=int((time.perf_counter() - started) * 1000))
