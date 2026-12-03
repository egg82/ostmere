"""What a pull request's CI plays of the whole game (docs/engineering.md, "Scope and test budget"), from what changed.

Run from app/: python -m tools.pr_plan --base-tree DIR [--saves DIR] [--full]   prints the plan as JSON; CI's `slice` job
reads it. DIR is a checkout of the commit the pull request is based on; --saves is the restored nightly's saved ends, and
without it every saved end counts as present. Each chapter's own inputs (tests/weektwo/keys.py) are hashed
in that tree and in this one: a chapter whose own inputs differ is touched.

  mode `full`   the label or a dispatch asked for everything: the nightly's chain, each chapter from the saved end before it
  mode `smoke`  a change every chapter reads (the engine, the loader, shared data, a rules' id, beats.yaml), week one's, or one
                the base cannot be compared with: no chapter's saved end before it is the base's, so the day-eight plays of
                the push routes from the start (tests marked `smoke`) stand for the engine. Where the change is one every
                chapter reads or week one's, `whole_game` names the shards that play too, from the start, in the job of
                their own: their readouts read the whole game through day twelve and no other job of the pull request
                reads them
  mode `slice`  only chapters' own files changed: each touched chapter's tests, from the base's saved end of the one before;
                the smoke instead where the last nightly holds no saved end of the chapter before one it would play (`why`).
                Where what the week-two tests read changed (keys.checks: a check, a counter, a readout), every chapter is in
                the slice and every shard plays: a chapter whose key did not move reads its own saved end, which the base's
                key still names, so only the chapters a touched one re-keys are played, each on from the one before.
                A chapter whose row of the checks' table (tests/weektwo/checks/chapters.toml) changed is in the slice
                too, re-keyed or not: its checks rerun on the saved end of the chapter before
  mode `none`   no chapter's inputs changed: nothing of week two plays
`chapters` are the chapters sliced (the touched ones, or every one where the checks changed), `files` the week-two test files changed, `base_keys` the keys the base's saves are under.
`shards` are the week-two shards the slice plays, one job each: a touched chapter's and those holding a changed test file's
tests (`file_shards`, from one collection), or all of them when the checks or a conftest changed,
and `left` the ones in tools/weektwo_shards.py NIGHTLY_ONLY, which the nightly plays; `smoke` has "smoke", and `whole_game` the WHOLE_GAME shards where the change is one every chapter reads or week one's.
"""
import json
import os
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from tests.weektwo import keys
from tests.weektwo.checks import chapter_checks
from tools import weektwo_shards
from tools.weektwo_shards import SMOKE, WHOLE_GAME, chapters_of, slice_shards

TESTS = "app/tests/weektwo/"


@dataclass(frozen=True)
class Snap:
    shared: str
    own: dict[str, str]
    key: dict[str, str]
    checks: str = ""
    """keys.checks; empty for a base older than it, which counts as changed."""
    checked: dict[str, str] = field(default_factory=dict[str, str])
    """Each chapter's row of the checks' table (chapter_checks.digests); a chapter missing from a base's counts as changed."""


def here() -> Snap:
    return Snap(keys.shared(), {c: keys.own(c) for c in keys.ORDER}, {c: keys.key(c) for c in keys.ORDER}, keys.checks(),
                chapter_checks.digests(chapter_checks.TABLE.read_text()))


def checked_in(tree: Path) -> dict[str, str]:
    table = tree / chapter_checks.TABLE_PATH
    return chapter_checks.digests(table.read_text()) if table.exists() else {}


def snapshot(tree: Path, module: str = "tests.weektwo.keys") -> Snap | None:
    """The shared digest, each chapter's own digest and key, as `tree` computes them (`module` prints them: keys.py, or what
    prints the same through a test session's memo); None where it has no chapter keys."""
    run = subprocess.run([sys.executable, "-m", module], cwd=tree / "app", capture_output=True, text=True,
                         check=False, env={**os.environ, "PYTHONPATH": "."})
    if run.returncode != 0:
        print(f"the base has no chapter keys: {run.stderr.strip().splitlines()[-1:]}", file=sys.stderr)
        return None
    found = json.loads(run.stdout)
    return Snap(str(found["shared"]), {str(c): str(d) for c, d in found["own"].items()},
                {str(c): str(k) for c, k in found["key"].items()}, str(found.get("checks", "")), checked_in(tree))


def changed_files(base_tree: Path) -> list[str]:
    """The files this checkout changes from the commit `base_tree` is at."""
    base = subprocess.run(["git", "-C", str(base_tree), "rev-parse", "HEAD"], capture_output=True, text=True, check=True)
    run = subprocess.run(["git", "diff", "--name-only", base.stdout.strip(), "HEAD"], capture_output=True, text=True, check=True)
    return run.stdout.split()


Saved = Callable[[str], bool]
"""Whether the base's saved end under this key is held."""
Placed = Callable[[list[str]], set[str] | None]
"""The week-two shards holding a test of any of these changed test files, or None for every shard."""


def file_shards(files: list[str], reads: dict[str, tuple[tuple[str, str] | None, str | None]] | None = None) -> set[str] | None:
    """The shards holding the tests of `files` (repository paths), from one collection of this checkout
    (weektwo_shards.placed, unless `reads` gives it): a file whose tests are none of the playthrough's holds none. A
    conftest is read by every test beside and under it, so a changed one is every shard; so is a collection that fails."""
    if any(Path(f).name == "conftest.py" for f in files):
        return None
    try:
        reads = weektwo_shards.placed() if reads is None else reads
    except SystemExit as e:
        print(f"the week-two tests did not collect, so every shard plays: {e}", file=sys.stderr)
        return None
    wanted = {f.removeprefix("app/") for f in files}
    return {s for node, read in reads.items() if node.split("::")[0] in wanted and (s := weektwo_shards.shard_of(*read))}


def plan(base: Snap | None, full: bool, changed: list[str], saved: Saved = lambda key: True,
         now: Snap | None = None, placed: Placed = file_shards) -> dict[str, object]:
    """The plan for a change from `base` to `now` (this checkout's keys when None)."""
    now = here() if now is None else now
    order = list(now.key)
    files = sorted(f for f in changed if f.startswith(TESTS) and (Path(f).name.startswith("test_") or Path(f).name == "conftest.py"))
    out: dict[str, object] = {"mode": "none", "chapters": [], "files": files, "base_keys": {},
                             "shards": [], "left": [], "whole_game": []}
    if full:
        return out | {"mode": "full"}
    if base is None:
        return out | {"mode": "smoke", "shards": ["smoke"], "why": "the base has no chapter keys"}
    out["base_keys"] = base.key
    if base.shared != now.shared:
        return out | {"mode": "smoke", "shards": [SMOKE], "whole_game": sorted(WHOLE_GAME), "why": "what every chapter reads changed"}
    touched = [c for c in order if base.own.get(c) != now.own[c]]
    if "week1" in touched:
        return out | {"mode": "smoke", "shards": [SMOKE], "whole_game": sorted(WHOLE_GAME), "why": "week one changed"}
    checks = base.checks != now.checks
    rechecked = {c for c in order[1:] if base.checked.get(c) != now.checked.get(c)}
    touched = order[1:] if checks else [c for c in order if c in touched or c in rechecked]
    if touched or files:
        held = placed(files) if files and not checks else set[str]()
        played, left = slice_shards(touched, checks or held is None, held or set())
        before = dict(zip(order[1:], order))
        absent = sorted({c for n in played for c in chapters_of(n) if c in before and not saved(base.key[before[c]])})
        if absent:
            return out | {"mode": "smoke", "shards": ["smoke"], "left": [],
                          "why": f"the last nightly holds no saved end of the chapter before {', '.join(absent)}"}
        return out | {"mode": "slice", "chapters": touched, "shards": played, "left": left}
    return out


def main(argv: list[str]) -> int:
    rest = argv[2:]
    found: Saved = lambda key: True
    if rest[:1] == ["--saves"] and len(rest) >= 2:
        root = Path(rest[1])
        found = lambda key: (root / key / "manifest.json").exists()
        rest = rest[2:]
    if argv[:1] != ["--base-tree"] or len(argv) < 2 or rest not in ([], ["--full"]):
        print(__doc__, file=sys.stderr)
        return 2
    tree = Path(argv[1])
    print(json.dumps(plan(snapshot(tree), rest == ["--full"], changed_files(tree), found)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
