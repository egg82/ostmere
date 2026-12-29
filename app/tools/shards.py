"""The ten shards of CI's `tests` job (docs/engineering.md, "Fast from the start").

Run from app/: python -m tools.shards a|b|...|j [pytest args]      runs one shard (what CI does);
               python -m tools.shards --check             exits 1 unless the shards together collect what one
                                                          unsharded run does (CI's `shards-cover` job).
Shards A, C and D are named paths, dealt by measured time so each runs about the same, and E to J are the suites of the new game
(issue 949), which grow with every item of its build; shard B is everything else, as an
--ignore of those same paths, so a new test directory lands in B and nothing falls between the shards.
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations

SHARDS = "abcdefghij"
A_PATHS = ("tests/saves", "tests/web")
A_LEAVES = ("tests/saves/catching_up",)   # under A_PATHS but shard D's
C_LEAVES = ("tests/game/bill", "tests/game/stops")   # under F_PATHS but shard C's
D_LEAVES = ("tests/game/ahead", "tests/game/pictured")   # under F_PATHS but shard D's
H_LEAVES = ("tests/game/shown",)   # under F_PATHS but shard H's
G_LEFT = ("tests/economy/nights",)   # under G_PATHS but shard H's: a third of their time
# under F_PATHS but shard J's: half of the taps' tests by time, for all of them are too long for either
J_LEAVES = tuple(f"tests/game/taps/test_{name}.py" for name in ("a_step", "counts_and_cures", "next_counts", "next_takes_all", "over_and_gone", "tap_a_round"))
E_LEAVES = ("tests/game/opening/cut_in", "tests/game/shown/hands")   # under I_PATHS and H_PATHS but shard E's
I_LEAVES = ("tests/game/runs",)   # under F_PATHS but shard I's
C_PATHS = ("tests/rules", "tests/harness", "tests/api/wire", *C_LEAVES)
D_PATHS = ("tests/saves/catching_up", "tests/api_contract", "tests/reminders", "tests/db", "tests/accounts", *D_LEAVES)
E_PATHS = ("tests/design", "tests/api/reset", *E_LEAVES)
G_PATHS = ("tests/economy",)
H_PATHS = (*H_LEAVES, *G_LEFT)
I_PATHS = ("tests/game/opening", *I_LEAVES)   # under F_PATHS but shard I's
J_PATHS = ("tests/story", "tests/scene", "tests/tools", *J_LEAVES)
F_PATHS = ("tests/game",)
# What `tests` runs: the playthrough-marked tests have their own jobs.
SELECT = ("-m", "not playthrough")


def shard_args(shard: str) -> list[str]:
    if shard == "a":
        return [*A_PATHS, *(f"--ignore={path}" for path in A_LEAVES)]
    if shard == "b":
        return [f"--ignore={path}" for path in A_PATHS + C_PATHS + D_PATHS + E_PATHS + F_PATHS + G_PATHS + H_PATHS + I_PATHS + J_PATHS]
    if shard == "c":
        return list(C_PATHS)
    if shard == "d":
        return list(D_PATHS)
    if shard == "e":
        return list(E_PATHS)
    if shard == "f":
        return [*F_PATHS, *(f"--ignore={path}" for path in (*C_LEAVES, *D_LEAVES, *H_LEAVES, *I_PATHS, *J_LEAVES))]
    if shard == "g":
        return [*G_PATHS, *(f"--ignore={path}" for path in G_LEFT)]
    if shard == "h":
        return [*H_PATHS, *(f"--ignore={path}" for path in E_LEAVES)]
    if shard == "i":
        return [*I_PATHS, *(f"--ignore={path}" for path in E_LEAVES)]
    if shard == "j":
        return list(J_PATHS)
    raise SystemExit(f"unknown shard {shard!r}: one of {', '.join(SHARDS)}")


def collected(extra: list[str], select: tuple[str, ...] = SELECT, env: dict[str, str] | None = None) -> set[str]:
    """The node ids pytest collects for these arguments, from its own -q listing (one `path::name` per line)."""
    run = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", *select, *extra],
                         capture_output=True, text=True, check=False, env=env)
    ids = {line for line in run.stdout.splitlines() if "::" in line}
    if run.returncode != 0 or not ids:
        sys.exit(f"collection failed (exit {run.returncode}, {len(ids)} ids):\n{run.stdout[-2000:]}{run.stderr[-2000:]}")
    return ids


def check() -> int:
    with ThreadPoolExecutor(1 + len(SHARDS)) as pool:
        whole, *parts = pool.map(collected, [[], *(shard_args(name) for name in SHARDS)])
    print(f"unsharded {len(whole)} tests; " + ", ".join(f"shard {name} {len(part)}" for name, part in zip(SHARDS, parts, strict=True)))
    both = {node for one, other in combinations(parts, 2) for node in one & other}
    missing, extra = whole.difference(*parts), set[str]().union(*parts) - whole
    for label, ids in (("in two shards", both), ("in no shard", missing), ("only in a shard", extra)):
        for node in sorted(ids)[:10]:
            print(f"{label}: {node}")
    return 1 if both or missing or extra else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--check"]:
        sys.exit(check())
    if len(sys.argv) < 2:
        sys.exit("usage: python -m tools.shards a|b|...|j|--check [pytest args]")
    os.execvp(sys.executable, [sys.executable, "-m", "pytest", *SELECT, *shard_args(sys.argv[1]), *sys.argv[2:]])
