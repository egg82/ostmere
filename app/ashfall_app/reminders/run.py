"""One run of the reminders job: find the devices due, claim each before sending to it, send, prune. Every number of
the run is on its last line."""

import logging
import time
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import Engine

from .. import logs
from ..clock import Clock
from ..db import reminders as store
from .deliver import deliver
from .due import due
from .sender import Sender
from .words import payload

log = logging.getLogger("ashfall.reminders")

RETENTION = timedelta(days=180)
"""A device whose player has not visited for this long is deleted."""
PRUNE_BATCH = 1000


@dataclass(frozen=True)
class Counts:
    due: int = 0
    sent: int = 0
    gone: int = 0
    failed: int = 0
    pruned: int = 0


def run(engine: Engine, sender: Sender, clock: Clock, off: tuple[str, ...] = ()) -> Counts:
    """`off`: the kinds this job doesn't send, named on the run's last line."""
    started = time.perf_counter()
    logs.info(log, "reminders.start")
    now = clock()
    with engine.connect() as conn:
        candidates = store.unsent(conn)
    ready = [d for d in candidates if due(
        d.visited_at, timedelta(hours=d.after_hours), d.last_sent_at, now, d.tz, d.send_from_hour, d.send_until_hour)]
    sent = gone = failed = 0
    for d in ready:
        with engine.begin() as conn:
            claimed = store.claim(conn, d.id, d.visited_at, now)
        if not claimed:
            continue
        went = deliver(engine, sender, store.Target(d.id, d.endpoint, d.p256dh, d.auth),
                       payload(d.account_id, d.visited_at), "reminder")
        sent, gone, failed = sent + (went == "ok"), gone + (went == "gone"), failed + (went == "error")
    with engine.begin() as conn:
        pruned = store.delete_unvisited_before(conn, now - RETENTION, PRUNE_BATCH)
    counts = Counts(len(ready), sent, gone, failed, pruned)
    logs.info(log, "reminders.run", due=counts.due, sent=sent, gone=gone, failed=failed, pruned=pruned,
              ms=int((time.perf_counter() - started) * 1000), **({"off": ",".join(off)} if off else {}))
    return counts
