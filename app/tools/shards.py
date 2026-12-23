"""The four shards of CI's `tests` job (docs/engineering.md, "Fast from the start").

Run from app/: python -m tools.shards a|b|c|d [pytest args]  runs one shard (what CI does);
               python -m tools.shards --check             exits 1 unless the shards together collect what one
                                                          unsharded run does (CI's `shards-cover` job).
Shards A, C and D are named paths, dealt by measured time so each runs about the same; shard B is everything else, as an
--ignore of those same paths, so a new test directory lands in B and nothing falls between the shards.
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

A_PATHS = ("tests/saves", "tests/web")
A_LEAVES = ("tests/saves/catching_up",)   # under A_PATHS but shard D's
C_PATHS = ("tests/rules", "tests/harness", "tests/api/wire")
D_PATHS = ("tests/saves/catching_up", "tests/api_contract", "tests/reminders", "tests/db", "tests/accounts")
# What `tests` runs: the playthrough-marked tests have their own jobs.
SELECT = ("-m", "not playthrough")


def shard_args(shard: str) -> list[str]:
    if shard == "a":
        return [*A_PATHS, *(f"--ignore={path}" for path in A_LEAVES)]
    if shard == "b":
        return [f"--ignore={path}" for path in A_PATHS + C_PATHS + D_PATHS]
    if shard == "c":
        return list(C_PATHS)
    if shard == "d":
        return list(D_PATHS)
    raise SystemExit(f"unknown shard {shard!r}: a, b, c or d")


def collected(extra: list[str], select: tuple[str, ...] = SELECT, env: dict[str, str] | None = None) -> set[str]:
    """The node ids pytest collects for these arguments, from its own -q listing (one `path::name` per line)."""
    run = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", *select, *extra],
                         capture_output=True, text=True, check=False, env=env)
    ids = {line for line in run.stdout.splitlines() if "::" in line}
    if run.returncode != 0 or not ids:
        sys.exit(f"collection failed (exit {run.returncode}, {len(ids)} ids):\n{run.stdout[-2000:]}{run.stderr[-2000:]}")
    return ids


def check() -> int:
    with ThreadPoolExecutor(5) as pool:
        whole, a, b, c, d = pool.map(collected, [[], *(shard_args(name) for name in "abcd")])
    print(f"unsharded {len(whole)} tests; shard a {len(a)}, shard b {len(b)}, shard c {len(c)}, shard d {len(d)}")
    both = (a & b) | (a & c) | (a & d) | (b & c) | (b & d) | (c & d)
    missing, extra = whole - a - b - c - d, (a | b | c | d) - whole
    for label, ids in (("in both shards", both), ("in neither shard", missing), ("only in a shard", extra)):
        for node in sorted(ids)[:10]:
            print(f"{label}: {node}")
    return 1 if both or missing or extra else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--check"]:
        sys.exit(check())
    if len(sys.argv) < 2:
        sys.exit("usage: python -m tools.shards a|b|c|d|--check [pytest args]")
    os.execvp(sys.executable, [sys.executable, "-m", "pytest", *SELECT, *shard_args(sys.argv[1]), *sys.argv[2:]])
