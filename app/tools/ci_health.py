#!/usr/bin/env python3
"""Report a repository's CI health from its last days of runs, and keep one open issue per problem.

    python ci_health.py --repo OWNER/NAME --budget-min 10 --full-budget-min 180 [--days 7] [--workflow CI] [--test-jobs REGEX] [--dry-run]

Two numbers, from the pull-request runs of the last --days:
  budget  the wall clock of successful runs (created to the last job's finish), median and worst, against --budget-min;
          a FULL run (its chapter-saves or playthrough-week-two jobs ran, which they do for the `playthroughs` label) is
          judged apart, against --full-budget-min, with its own median, worst and slowest list
  reruns  runs with a later attempt that passed whose FIRST attempt failed a test job (a job matching --test-jobs that
          concluded `failure`: a run cancelled by a newer push or a label is not one), with the failing test ids from
          that attempt's log. A rerun that passed is a flaky test, or a test that depends on the runner.
Over budget, or any rerun: one open issue per kind (labels ci-health-budget, ci-health-reruns) is created or its body
replaced, never duplicated. Otherwise one logfmt line, exit 0. A forge error exits 1 with its message, except a transient
one (HTTP 5xx, a network error): that is retried with backoff (`event=ci_health.retry`), and if it persists the report
is skipped with `event=ci_health.unavailable` in the log and the job summary, exit 0, since the nightly is red only for
wrong results and a report that could not be fetched is none.

Standard library only, no import from the repository it runs in: copy this file. Everything that speaks to the forge is
`GitHub` below (the `gh` CLI, which needs GH_TOKEN with actions: read and issues: write); a GitLab variant implements the
same five methods over `glab api` and nothing else changes. A run that did not finish has no wall clock and is skipped.
"""
import argparse
import json
import os
import re
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Protocol

KINDS = {"budget": "CI: pull requests over the wall-clock budget", "reruns": "CI: runs that failed a test job and passed on rerun"}
LABEL = "ci-health-{}"
FULL_JOBS = re.compile(r"^(chapter-saves|playthrough-week-two)")
"""Jobs `ci.yml` runs only when its `full` output is true (the `playthroughs` label, a manual run, or a push): the run's own record of being a full one."""
TRIES, PAUSE = 4, 5.0
"""Attempts at a forge call that fails transiently, and the first pause between them (doubled each time)."""
TRANSIENT = re.compile(r"HTTP (5\d\d)|(?i:dial tcp|connection (?:reset|refused)|timed? ?out|unexpected EOF|no such host|TLS handshake|temporary failure)")


@dataclass(frozen=True)
class Run:
    id: int
    attempt: int
    conclusion: str
    wall_min: float
    url: str
    full: bool = False


@dataclass(frozen=True)
class FailedJob:
    name: str
    url: str
    log: str


class Forge(Protocol):
    def pr_runs(self, since: datetime, workflow: str) -> list[Run]: ...
    def is_full(self, run: Run) -> bool: ...
    def failed_jobs(self, run: Run, attempt: int, name: re.Pattern[str]) -> list[FailedJob]: ...
    def open_issue(self, kind: str) -> int | None: ...
    def create_issue(self, kind: str, title: str, body: str) -> int: ...
    def update_issue(self, number: int, title: str, body: str) -> None: ...
    def close_issue(self, number: int, comment: str) -> None: ...


Gh = Callable[[list[str]], str]


class Unavailable(SystemExit):
    """The forge kept failing transiently through every retry."""


def gh_cli(args: list[str]) -> str:
    for attempt in range(1, TRIES + 1):
        done = subprocess.run(["gh", *args], capture_output=True, text=True, check=False)
        if done.returncode == 0:
            return done.stdout
        message = f"gh {' '.join(args[:3])} failed: {done.stderr.strip()[-300:]}"
        transient = TRANSIENT.search(done.stderr)
        if not transient:
            sys.exit(message)
        if attempt == TRIES:
            raise Unavailable(message)
        print(f"event=ci_health.retry status={transient[1] or 'network'} attempt={attempt}", flush=True)
        time.sleep(PAUSE * 2 ** (attempt - 1))
    raise AssertionError("unreachable")


def parse(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


class GitHub:
    """The forge calls, over `gh` (replaceable by `gh` as a function for a test that serves captured responses)."""

    def __init__(self, repo: str, gh: Gh = gh_cli) -> None:
        self.repo, self.gh = repo, gh

    def lines(self, path: str, *fields: str, jq: str) -> list[dict[str, Any]]:
        out = self.gh(["api", "-X", "GET", f"repos/{self.repo}/{path}", *fields, "--paginate", "--jq", jq])
        return [json.loads(line) for line in out.splitlines() if line.strip()]

    def pr_runs(self, since: datetime, workflow: str) -> list[Run]:
        raw = self.lines("actions/runs", "-f", "event=pull_request", "-f", f"created=>={since:%Y-%m-%d}", "-f", "per_page=100",
                         jq=".workflow_runs[]")
        return [Run(r["id"], r["run_attempt"], r["conclusion"] or "", (parse(r["updated_at"]) - parse(r["created_at"])).total_seconds() / 60,
                    r["html_url"]) for r in raw
                if r["name"] == workflow and r["status"] == "completed" and parse(r["created_at"]) >= since]

    def is_full(self, run: Run) -> bool:
        """Whether a job of the full playthroughs ran in the run's last attempt (a skipped one does not count). The jobs
        API 502s on large runs, so a page is fetched at 30 (`gh_cli` retries the 502)."""
        path = f"actions/runs/{run.id}/attempts/{run.attempt}/jobs"
        jq = '{total: .total_count, ran: [.jobs[] | select(.conclusion != "skipped") | .name]}'
        page, total = 1, 1
        while (page - 1) * 30 < total:
            seen = json.loads(self.gh(["api", "-X", "GET", f"repos/{self.repo}/{path}", "-f", "per_page=30", "-f", f"page={page}", "--jq", jq]))
            if any(FULL_JOBS.search(n) for n in seen["ran"]):
                return True
            total, page = seen["total"], page + 1
        return False

    def failed_jobs(self, run: Run, attempt: int, name: re.Pattern[str]) -> list[FailedJob]:
        jobs = self.lines(f"actions/runs/{run.id}/attempts/{attempt}/jobs", jq=".jobs[]")
        return [FailedJob(j["name"], j["html_url"], self.gh(["api", "--allow-escape-sequences", f"repos/{self.repo}/actions/jobs/{j['id']}/logs"]))
                for j in jobs if j["conclusion"] == "failure" and name.search(j["name"])]

    def open_issue(self, kind: str) -> int | None:
        found = json.loads(self.gh(["issue", "list", "-R", self.repo, "--label", LABEL.format(kind), "--state", "open", "--json", "number"]))
        return int(found[0]["number"]) if found else None

    def create_issue(self, kind: str, title: str, body: str) -> int:
        self.gh(["label", "create", LABEL.format(kind), "-R", self.repo, "--force", "--description", "opened by ci_health.py"])
        url = self.gh(["issue", "create", "-R", self.repo, "--title", title, "--body", body, "--label", LABEL.format(kind)]).strip()
        return int(url.rsplit("/", 1)[-1])

    def update_issue(self, number: int, title: str, body: str) -> None:
        self.gh(["issue", "edit", str(number), "-R", self.repo, "--title", title, "--body", body])

    def close_issue(self, number: int, comment: str) -> None:
        self.gh(["issue", "close", str(number), "-R", self.repo, "--comment", comment])


def failing_tests(log: str) -> list[str]:
    """The test ids a job's log names: pytest's `FAILED <id>` and `ERROR <id>` lines (a teardown failure, the per-test
    time ceiling's among them, is an ERROR), else, for a test killed by pytest-timeout (which prints no summary), the
    last test frame in the stack it dumps after its banner."""
    found = list(dict.fromkeys(re.findall(r"\b(?:FAILED|ERROR) (\S+::\S+)", log)))
    if found or "Timeout +" not in log:
        return found
    frames = re.findall(r'/(tests/[\w/.-]+\.py)", line \d+, in (test_\w+)', log.split("Timeout +", 1)[1])
    return [f"{path}::{name} (timeout)" for path, name in frames[-1:]]


def median_worst(runs: list[Run]) -> tuple[float, float] | None:
    ok = [r.wall_min for r in runs if r.conclusion == "success"]
    return (statistics.median(ok), max(ok)) if ok else None


def split(forge: Forge, runs: list[Run]) -> list[Run]:
    """The runs with `full` set, asked of the forge for each run that passed (only those count toward a wall clock)."""
    return [replace(r, full=forge.is_full(r)) if r.conclusion == "success" else r for r in runs]


def reruns(forge: Forge, runs: list[Run], test_jobs: re.Pattern[str]) -> list[tuple[Run, list[FailedJob]]]:
    """Runs that passed on a later attempt, with the test jobs their first attempt failed (those with none are left out)."""
    found = [(r, forge.failed_jobs(r, 1, test_jobs)) for r in runs if r.attempt > 1 and r.conclusion == "success"]
    return [(r, jobs) for r, jobs in found if jobs]


def budget_body(kind: str, stats: tuple[float, float], budget: float, days: int, runs: list[Run]) -> str:
    slow = sorted((r for r in runs if r.conclusion == "success" and r.wall_min > budget), key=lambda r: -r.wall_min)[:10]
    rows = "\n".join(f"- {r.wall_min:.0f} min: {r.url}" for r in slow)
    return (f"Pull-request {kind} runs of the last {days} days that passed: median {stats[0]:.1f} min, worst {stats[1]:.1f} min; "
            f"the budget is {budget:g} min.\n\nSlowest over it:\n{rows}\n")


def rerun_body(found: list[tuple[Run, list[FailedJob]]], days: int) -> str:
    out = [f"Pull-request runs of the last {days} days whose first attempt failed a test job and that passed on a later attempt:\n"]
    for run, jobs in found:
        out.append(f"- {run.url}")
        for job in jobs:
            ids = failing_tests(job.log)
            out.append(f"  - {job.name} ({job.url}): " + (", ".join(f"`{i}`" for i in ids) if ids else "no test id in the log"))
    return "\n".join(out) + "\n"


def upsert(forge: Forge, kind: str, body: str, dry: bool) -> str:
    if dry:
        return "dry-run"
    number = forge.open_issue(kind)
    if number is None:
        return f"created #{forge.create_issue(kind, KINDS[kind], body)}"
    forge.update_issue(number, KINDS[kind], body)
    return f"updated #{number}"


def settle(forge: Forge, kind: str, comment: str, dry: bool) -> str:
    """Close the kind's open issue once tonight shows no problem, so a cleared problem's body never reads as current."""
    number = None if dry else forge.open_issue(kind)
    if number is None:
        return ""
    forge.close_issue(number, comment)
    return f"closed #{number}"


def run(forge: Forge, budget: float, full_budget: float, days: int, workflow: str, test_jobs: re.Pattern[str], dry: bool, now: datetime) -> int:
    runs = split(forge, forge.pr_runs(now - timedelta(days=days), workflow))
    found = reruns(forge, runs, test_jobs)
    kinds = [("default", [r for r in runs if not r.full], budget), ("full", [r for r in runs if r.full], full_budget)]
    judged = [(kind, median_worst(rs), limit, rs) for kind, rs, limit in kinds]
    over = [(kind, stats, limit, rs) for kind, stats, limit, rs in judged if stats is not None and stats[0] > limit]
    actions: list[str] = []
    if over:
        actions.append("budget " + upsert(forge, "budget", "\n".join(budget_body(k, st, lim, days, rs) for k, st, lim, rs in over), dry))
    elif any(stats is not None for _, stats, _, _ in judged):
        within = "; ".join(f"{k} median {st[0]:.1f} min within {lim:g}" for k, st, lim, _ in judged if st is not None)
        if done := settle(forge, "budget", f"Back within budget: {within}.", dry):
            actions.append("budget " + done)
    if found:
        actions.append("reruns " + upsert(forge, "reruns", rerun_body(found, days), dry))
    elif runs and (done := settle(forge, "reruns", f"No pull-request run of the last {days} days passed only on a rerun.", dry)):
        actions.append("reruns " + done)
    figures = " ".join(f"{k}_runs={sum(r.conclusion == 'success' for r in rs)} {k}_median_min={f'{st[0]:.1f}' if st else 'unknown'} "
                       f"{k}_worst_min={f'{st[1]:.1f}' if st else 'unknown'} {k}_budget_min={lim:g}" for k, st, lim, rs in judged)
    print(f"event=ci_health days={days} {figures} reruns_passed={len(found)} issues={';'.join(actions) or 'none'}")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--budget-min", type=float, required=True, help="the budget of a default run")
    ap.add_argument("--full-budget-min", type=float, required=True, help="the budget of a full run")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--workflow", default="CI")
    ap.add_argument("--test-jobs", default=r"^(tests|playthrough|chapter-saves)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    try:
        return run(GitHub(a.repo), a.budget_min, a.full_budget_min, a.days, a.workflow, re.compile(a.test_jobs), a.dry_run, datetime.now(timezone.utc))
    except Unavailable as gone:
        print(f"event=ci_health.unavailable tries={TRIES} error={str(gone.code)!r}")
        if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(summary, "a") as out:
                out.write(f"ci-health skipped: GitHub kept failing after {TRIES} tries ({gone.code}). No report tonight.\n")
        return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
