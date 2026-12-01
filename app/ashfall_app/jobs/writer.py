"""The writer's queued jobs (db/writer_jobs.py), drained by the jobs worker's minute run: each job claimed is asked of
the writer through the queue (writer/queue.py), so the day's budget and the save's draw count hold across runs and
sites, and a line the writer wrote is stored for the save's next open. A job answered by its stand-in (the null writer,
a failed or timed-out call, a cap reached) stores nothing: the page words that day itself."""

import logging
import time
from collections.abc import Callable
from datetime import date

from sqlalchemy import Engine

from .. import logs
from ..db import unit
from ..db import writer_jobs as rows
from ..db.writer_counts import PgCounts, PgDraws
from ..rules import people
from ..rules.schema import Opening
from ..writer.queue import Queue
from ..writer.service import Writer

log = logging.getLogger("ashfall.writer")

RUN_S = 15.0
"""Wall seconds a run starts jobs for; a call already out finishes (live.json's timeout bounds it)."""


def drain(engine: Engine, writer: Writer, opening: Callable[[], Opening], today: Callable[[], date],
          run_s: float = RUN_S) -> int:
    """Runs queued jobs one at a time until none is left or `run_s` has passed; the lines stored."""
    t0 = time.perf_counter()
    queue = Queue(writer, today, counts=PgCounts(engine), draws=PgDraws(engine))
    claimed = stored = 0
    while time.perf_counter() - t0 < run_s:
        with unit.begin(engine) as conn:
            batch = rows.claim(conn, 1)
        if not batch:
            break
        claimed += len(batch)
        stored += sum(_run(engine, queue, opening(), job) for job in batch)
    if claimed:
        logs.info(log, "writer.drain", claimed=claimed, stored=stored, ms=int((time.perf_counter() - t0) * 1000))
    return stored


def _run(engine: Engine, queue: Queue, o: Opening, claimed: rows.Claimed) -> int:
    """One claimed job asked and its line stored when the writer wrote one: 1, or 0."""
    if claimed.kind != rows.ARRIVAL:
        logs.warning(log, "writer.job.skip", kind=claimed.kind, save=logs.tag(str(claimed.save_id)), reason="unknown")
        return 0
    mentions = people.mention_keys(o)
    with unit.read(engine) as conn:
        keys = rows.day_keys(conn, claimed.save_id, claimed.day, sorted(people.arrival_keys(o)))
    if not keys:
        return 0
    lanes = [mentions[k][1] for k in keys]
    stand_in, facts = people.arrival(o, claimed.save_id, claimed.day, lanes)
    save = str(claimed.save_id)
    queue.visit(save, claimed.returning)
    job = queue.ask(save, claimed.kind, stand_in, facts)
    answered = queue.drain()
    if job is None or len(answered) != 1 or answered[0][1] == job.stand_in:
        return 0
    line = rows.WrittenRecord(claimed.kind, claimed.day, len(lanes), answered[0][1])
    with unit.begin(engine) as conn:
        return rows.keep_lines(conn, claimed.save_id, [line])
