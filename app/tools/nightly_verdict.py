#!/usr/bin/env python3
"""Tell a nightly that has readouts to refresh, which never turns it red (issues #573, #591).

Standard library only: the workflow runs it without installing anything. Subcommands, each a step of the workflow:

  verdict      a readout job's own record (.github/actions/readout-verdict): did every step before the drift step
               succeed, and which readouts changed. Written as JSON under --out.
  report       a readout job's last step (.github/actions/readout-differs): list the readouts that differ in the job log and
               summary with the pull command. Always exits 0, on every event: a readout that differs is read, not gated, and
               the nightly's refresh pull request carries it. A run red for it would hold the release.
  drift        ci-ok's decision from the downloaded verdicts: prints `drift=true` when any readout changed.
  decide       the nightly's decision from the called workflow's `drift` and the other nightly jobs' results: prints
               `refresh=true|false`.
  held         `release`'s check: exit 1 (hold) when the last nightly failed or was cancelled, unless every failed or cancelled job
               (saved under --jobs by the workflow) failed only on a time limit: a pytest-timeout or the per-test wall-clock ceiling on every failing test, a pytest-timeout
               that exited the run (its banner, then the job's exit, no summary), or the job's own execution limit. A wrong result, a failure with no summary or banner, a log that is missing or
               empty, or no failed job found at all holds. Prints `release.gate job=<name> class=time|real|skipped` per job.
  body         the refresh pull request's body from changed paths on stdin.
  title        its title from the same paths: readouts, the chapter-save cost table (tools/ci_costs.json), or both.

A nightly is red only for a failed test or a failed refresh push.
"""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

Record = dict[str, Any]


def write_verdict(job: str, index: int, total: int, status: str, readouts: Path, out: Path) -> Path:
    names = sorted(p.name for p in readouts.rglob("*") if p.is_file()) if readouts.is_dir() else []
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{job}-{index}.json"
    target.write_text(json.dumps({"job": job, "index": index, "total": total, "tests_ok": status == "success", "changed": names}))
    return target


def load_verdicts(directory: Path) -> dict[str, list[Record]]:
    found: dict[str, list[Record]] = {}
    for f in sorted(directory.rglob("*.json")) if directory.is_dir() else []:
        v = json.loads(f.read_text())
        found.setdefault(v["job"], []).append(v)
    return found


def drifted(verdicts: dict[str, list[Record]]) -> bool:
    """True when any leg of any job lists a changed readout."""
    return any(v["changed"] for legs in verdicts.values() for v in legs)


def refresh(drift: str, deep: str, health: str) -> bool:
    return drift == "true" and deep == "success" and health == "success"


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


def report(run_id: str, readouts: Path, summary: Path | None) -> None:
    names = sorted(p.name for p in readouts.rglob("*") if p.is_file()) if readouts.is_dir() else []
    if not names:
        return
    text = "".join(f"readout differs from its committed text: {n}\n" for n in names)
    text += f"pull: cd app && python -m tools.readouts_pull {run_id}\n"
    sys.stdout.write(text)
    if summary:
        with summary.open("a") as f:
            f.write("### Readouts that differ from their committed text\n\n" + "".join(f"- `{n}`\n" for n in names)
                    + f"\nPull them with `cd app && python -m tools.readouts_pull {run_id}`.\n")


COSTS = "app/tools/ci_costs.json"


def body(paths: list[str]) -> str:
    ids = sorted(Path(p).stem for p in paths if p.endswith(".txt"))
    text = ""
    if ids:
        text = "Readouts that differ from their committed text, pulled from the nightly's `readouts-new-*` artifacts:\n\n" + "".join(f"- `{i}`\n" for i in ids)
    if COSTS in paths:
        text += ("\n" if text else "") + ("The chapter-save cost table, refreshed from the last runs' logs (`python -m tools.ci_costs`); "
                                         "`tests/tools/test_saves_plan.py` fails here when a planned job's predicted time is over its cap.\n")
    return text


def title(paths: list[str], run: str) -> str:
    what = ["readouts"] * any(p.endswith(".txt") for p in paths) + ["chapter-save costs"] * (COSTS in paths)
    return f"Refresh {' and '.join(what)} from nightly {run}"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verdict")
    v.add_argument("--job", required=True)
    v.add_argument("--index", type=int, default=0)
    v.add_argument("--total", type=int, default=1)
    v.add_argument("--status", required=True)
    v.add_argument("--readouts", type=Path, required=True)
    v.add_argument("--out", type=Path, required=True)
    r = sub.add_parser("drift")
    r.add_argument("--verdicts", type=Path, required=True)
    d = sub.add_parser("decide")
    d.add_argument("--drift", default="")
    d.add_argument("--deep", default="")
    d.add_argument("--health", default="")
    h = sub.add_parser("held")
    h.add_argument("--conclusion", default="")
    h.add_argument("--jobs", type=Path)
    rp = sub.add_parser("report")
    rp.add_argument("--run", required=True)
    rp.add_argument("--readouts", type=Path, required=True)
    rp.add_argument("--summary", type=Path)
    sub.add_parser("body")
    t = sub.add_parser("title")
    t.add_argument("--run", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "verdict":
        write_verdict(a.job, a.index, a.total, a.status, a.readouts, a.out)
    elif a.cmd == "drift":
        print(f"drift={str(drifted(load_verdicts(a.verdicts))).lower()}")
    elif a.cmd == "decide":
        print(f"refresh={str(refresh(a.drift, a.deep, a.health)).lower()}")
    elif a.cmd == "held":
        classes = classify_jobs(a.jobs) if a.jobs else None
        for job, cls in (classes or {}).items():
            print(f"release.gate job={job} class={cls}")
        is_held = held(a.conclusion, classes)
        print(f"release.gate held={str(is_held).lower()}")
        if is_held:
            print("HOLDING: the last nightly on main failed.", file=sys.stderr)
            return 1
    elif a.cmd == "report":
        report(a.run, a.readouts, a.summary)
    elif a.cmd == "title":
        print(title(sys.stdin.read().split(), a.run))
    else:
        sys.stdout.write(body(sys.stdin.read().split()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
