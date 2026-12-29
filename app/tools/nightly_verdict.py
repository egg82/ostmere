#!/usr/bin/env python3
"""`release`'s check on the last nightly (.github/workflows/ci.yml). Standard library only: the workflow runs it without
installing anything.

  held         exit 1 (hold) when the last nightly failed or was cancelled, unless every failed or cancelled job
               (saved under --jobs by the workflow) failed only on a time limit: a pytest-timeout or the per-test wall-clock
               ceiling on every failing test, a pytest-timeout that exited the run (its banner, then the job's exit, no
               summary), or the job's own execution limit. A wrong result, a failure with no summary or banner, a log that
               is missing or empty, or no failed job found at all holds. Prints `release.gate job=<name>
               class=time|real|skipped` per job.
"""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

Record = dict[str, Any]

SUMMARY = re.compile(r"^(?:\S+Z )?(?:FAILED|ERROR) (\S+)(?: - (.*))?$")
TIME_REASON = re.compile(r"Timeout \(>[\d.]+ ?s\) from pytest-timeout|took [\d.]+s of wall clock .* over the [\d.]+s per-test ceiling")
THREAD_TIMEOUT = re.compile(r"\+{5,} Timeout \+{5,}\n(?:.*\n)*?(?:\S+Z )?##\[error\]Process completed with exit code")
JOB_LIMIT = "exceeded the maximum execution time"


def read_text(path: Path) -> str:
    return path.read_text(errors="replace") if path.is_file() else ""


def classify(meta: Record, log: str, annotations: str) -> str:
    """`skipped` for the aggregator, `time` when the job failed only on a time limit, else `real`."""
    name = meta.get("name", "")
    if name == "ci-ok" or name.endswith("/ ci-ok"):
        return "skipped"
    if meta.get("conclusion") == "cancelled":
        return "time" if JOB_LIMIT in annotations else "real"
    reasons = [m.group(2) for m in map(SUMMARY.match, log.splitlines()) if m]
    if not reasons:
        return "time" if THREAD_TIMEOUT.search(log) else "real"
    return "time" if all(r and TIME_REASON.search(r) for r in reasons) else "real"


def classify_jobs(directory: Path) -> dict[str, str]:
    """Each saved job's class, keyed by its name (`<id>.json` meta, `<id>.log`, `<id>.annotations.json`)."""
    found: dict[str, str] = {}
    for f in sorted(directory.glob("*.json")) if directory.is_dir() else []:
        if f.name.endswith(".annotations.json"):
            continue
        meta = json.loads(f.read_text())
        base = f.with_suffix("")
        found[f"{meta['name']} ({f.stem})"] = classify(meta, read_text(base.with_suffix(".log")), read_text(base.with_suffix(".annotations.json")))
    return found


def held(conclusion: str, classes: dict[str, str] | None = None) -> bool:
    """Whether `release` holds: the last completed nightly failed or was cancelled, and not only on time limits.

    `classes` is `classify_jobs`' answer for that run; a failed run with no failed job in it is unknown, so it holds."""
    if conclusion not in ("failure", "cancelled"):
        return False
    return not classes or "real" in classes.values() or set(classes.values()) == {"skipped"}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("held")
    h.add_argument("--conclusion", default="")
    h.add_argument("--jobs", type=Path)
    a = ap.parse_args(argv)
    classes = classify_jobs(a.jobs) if a.jobs else None
    for job, cls in (classes or {}).items():
        print(f"release.gate job={job} class={cls}")
    is_held = held(a.conclusion, classes)
    print(f"release.gate held={str(is_held).lower()}")
    if is_held:
        print("HOLDING: the last nightly on main failed.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
