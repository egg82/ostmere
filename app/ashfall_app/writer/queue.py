"""The writer's queue: jobs for worlds whose player came back today, run against the daily budget. A job the budget
cannot cover is answered with its stand-in, so the player never sees a cap."""

import logging
from collections import deque
from collections.abc import Callable, Mapping
from datetime import date

from .. import logs
from . import budget as budgets
from .counts import DayCounts, Draws, MemoryCounts, MemoryDraws
from .interface import Job
from .kinds import Attrs
from .service import Writer

log = logging.getLogger("ashfall.writer")


class Queue:
    """Today's visits and spent calls are `counts`, read back on every step, so a restarted or second process picks
up where the day stands; the default keeps them in memory. Queued jobs are in memory only: one lost with its process
is answered by its stand-in, as a job over a cap is. Each save's jobs per kind are `draws`, so a job's draw follows
the save across restarts and days."""

    def __init__(self, writer: Writer, today: Callable[[], date], budget: budgets.Budget = budgets.DEFAULT,
                 counts: DayCounts | None = None, draws: Draws | None = None) -> None:
        self.writer = writer
        self.today = today
        self.budget = budget
        self.counts = counts if counts is not None else MemoryCounts()
        self.draws = draws if draws is not None else MemoryDraws()
        self._pending: deque[Job] = deque()
        self._day = today()
        self._visits: dict[str, int] = {}
        self._spent: dict[str, int] = {}

    def visit(self, save_id: str, returning_days: int) -> None:
        """The save's player came back today, `returning_days` days they have come back before."""
        self._roll()
        self._visits[save_id] = budgets.weight(self.budget, returning_days)
        self.counts.visit(self._day, save_id, self._visits[save_id])

    def ask(self, save_id: str, kind: str, stand_in: str, facts: Mapping[str, Attrs]) -> Job | None:
        """The job queued, its draw the save's count of earlier jobs of the kind; None, nothing queued and nothing
        counted, for a save whose player has not come back today."""
        self._roll()
        if save_id not in self._visits:
            self._log("skip", kind, save_id, "abandoned")
            return None
        job = Job(save_id, kind, stand_in, facts, self.draws.take(save_id, kind))
        self._pending.append(job)
        return job

    def drain(self) -> list[tuple[Job, str]]:
        """Run every queued job, oldest first: the written text, or the stand-in when over a cap."""
        out: list[tuple[Job, str]] = []
        while self._pending:
            job = self._pending.popleft()
            self._roll()
            reason = self._over(job)
            if reason:
                self._log("skip", job.kind, job.save_id, reason)
                out.append((job, job.stand_in))
                continue
            self._spent[job.save_id] = self._spent.get(job.save_id, 0) + 1
            self.counts.spend(self._day, job.save_id)
            text = self.writer.write(job)
            self._log("run", job.kind, job.save_id, "ok")
            out.append((job, text))
        return out

    def _over(self, job: Job) -> str | None:
        if sum(self._spent.values()) >= self.budget.global_daily:
            return "global_cap"
        weights = list(self._visits.values())
        own = self._visits.get(job.save_id)
        if own is None:
            return "abandoned"
        if self._spent.get(job.save_id, 0) >= budgets.allowance(self.budget, own, weights):
            return "save_cap"
        return None

    def _roll(self) -> None:
        """Today's counts as the store has them."""
        self._day = self.today()
        self._visits, self._spent = self.counts.load(self._day)

    def _log(self, event: str, kind: str, save_id: str, reason: str) -> None:
        logs.info(log, f"writer.job.{event}", kind=kind, save=logs.tag(save_id), reason=reason,
                  save_spent=self._spent.get(save_id, 0), global_spent=sum(self._spent.values()),
                  worlds=len(self._visits), pending=len(self._pending))
