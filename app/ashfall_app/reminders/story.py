"""One pass of the story notice (docs/design/reminders.md, "The story notice"), run by the reminders job after the
saves' catch-up: each device that takes it is asked whether a story moment landed since its last visit, unseen; one whose
absence has none, or already had its notice, sends nothing; one outside its notification times waits, unclaimed. A
device is claimed, then sent to, once per absence: a visit re-arms it. One line per send and per skip, and every
number of the pass on its last."""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Engine

from .. import logs
from ..clock import Clock
from ..db import story as store
from .deliver import deliver
from .due import open_now, story_state
from .sender import Sender
from .words import story_payload

log = logging.getLogger("ashfall.reminders")

type Moment = Callable[[int, int], datetime | None]
"""(save id, account id) to when the first story moment the player has not seen landed, or None."""


@dataclass(frozen=True)
class StoryCounts:
    devices: int = 0
    sent_before: int = 0
    outside_hours: int = 0
    sent: int = 0
    gone: int = 0
    failed: int = 0


def run_story(engine: Engine, sender: Sender, clock: Clock, moment: Moment) -> StoryCounts:
    started, now = time.perf_counter(), clock()
    with engine.connect() as conn:
        found = store.takers(conn)
    moments: dict[int, datetime | None] = {}
    sent_before = outside = 0
    went: list[str] = []
    for d in found:
        if d.save_id is None:
            continue
        if d.account_id not in moments:
            moments[d.account_id] = moment(d.save_id, d.account_id)
        state = story_state(d.visited_at, moments[d.account_id], d.sent_at, now)
        if state == "none":
            continue
        if state == "sent":
            sent_before += 1
            continue
        if not open_now(now, d.tz, d.send_from_hour, d.send_until_hour):
            outside += 1
            logs.info(log, "story.skip", device=d.target.id, why="outside_hours")
            continue
        with engine.begin() as conn:
            claimed = store.claim(conn, d.target.id, d.visited_at, now)
        if not claimed:
            continue
        result = deliver(engine, sender, d.target, story_payload(d.account_id, d.visited_at), "story")
        went.append(result)
        logs.info(log, "story.sent", device=d.target.id, result=result)
    counts = StoryCounts(len(found), sent_before, outside, went.count("ok"), went.count("gone"), went.count("error"))
    logs.info(log, "story.run", devices=counts.devices, sent_before=sent_before, outside_hours=outside,
              sent=counts.sent, gone=counts.gone, failed=counts.failed, ms=int((time.perf_counter() - started) * 1000))
    return counts
