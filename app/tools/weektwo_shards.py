"""The shards of CI's `playthrough-week-two` job: which job runs each week-two test (tests/weektwo).

A test goes to the shard naming its play (tests/weektwo/conftest.py, `play_of`) as "chapter-route", else the one naming
its play's chapter, else, reading no play, the one naming NO_PLAY. A test marked `weektwo_shard(name)` goes to that shard whatever it reads. Every reader of a play lands in one shard, so no job
plays another's plays again. Kept out of tests/weektwo so a change here leaves the saved ends' key alone (ends.py).

WEEKTWO_SHARD=<name> runs one shard; unset, every test runs.
WEEKTWO_SLICE=<chapter>[,<chapter>...] runs a pull request's slice: the tests that play those chapters, each from the saved
end of the chapter before (ASHFALL_BASE_KEYS, tests/weektwo/ends.py), less the ones that read a chapter's own saved end, readings
or rebased save, which only the full run writes. WEEKTWO_SLICE=smoke runs the tests marked `smoke`, played from the start.
WEEKTWO_FILES=<repo-relative path>[,...] adds every test of those week-two test files to a slice.
Run from app/: python -m tools.weektwo_shards --check   exits 1 unless each week-two playthrough test is selected by
                                                        exactly one shard, so a chapter added to routes.CHAPTERS fails
                                                        CI until a shard names it; then prints `matrix=<json>`, the
                                                        shard names, which CI's `shards-cover` hands the week-two job.
                                                        One collection places every test (`Placer`) by the same
                                                        `shard_of` the conftest applies under WEEKTWO_SHARD, so the
                                                        check's time does not grow with the shards.
"""
import contextlib
import io
import json
import os
import sys
from pathlib import Path

import pytest

NO_PLAY = "no-play"
SHARDS: dict[str, frozenset[str]] = {
    "eight": frozenset({"eight", NO_PLAY}),
    "nine": frozenset({"nine"}),
    "eleven": frozenset({"eleven"}),
    "twelve-typical": frozenset({"twelve-typical"}),
    "twelve": frozenset({"twelve"}),
    "fifteen": frozenset({"fifteen"}),
    "sixteen": frozenset({"sixteen"}),
    "eighteen": frozenset({"eighteen"}),
    "nineteen": frozenset({"nineteen"}),
    "twentytwo": frozenset({"twentytwo"}),
    "twentythree": frozenset({"twentythree"}),
    "twentyfive-sharp": frozenset({"twentyfive-sharp"}),
    "twentyfive-whenever": frozenset({"twentyfive-whenever"}),
    "twentyfive": frozenset({"twentyfive"}),
    "twentyseven-sharp": frozenset({"twentyseven-sharp"}),
    "twentyseven-whenever": frozenset({"twentyseven-whenever"}),
    "twentyseven": frozenset({"twentyseven"}),
    "twentynine-sharp": frozenset({"twentynine-sharp"}),
    "twentynine-whenever": frozenset({"twentynine-whenever"}),
    "twentynine": frozenset({"twentynine"}),
    "thirty-sharp": frozenset({"thirty-sharp"}),
    "thirty-whenever": frozenset({"thirty-whenever"}),
    "thirty": frozenset({"thirty"}),
    "thirtyone-sharp": frozenset({"thirtyone-sharp"}),
    "thirtyone-whenever": frozenset({"thirtyone-whenever"}),
    "thirtyone": frozenset({"thirtyone"}),
    "thirtythree-sharp": frozenset({"thirtythree-sharp"}),
    "thirtythree-whenever": frozenset({"thirtythree-whenever"}),
    "thirtythree": frozenset({"thirtythree"}),
    "thirtythree-typical-b": frozenset({"thirtythree-typical-b"}),
    "thirtythree-whenever-b": frozenset({"thirtythree-whenever-b"}),
    "thirtysix-sharp": frozenset({"thirtysix-sharp"}),
    "thirtysix-whenever": frozenset({"thirtysix-whenever"}),
    "thirtysix": frozenset({"thirtysix"}),
    "thirtysix-typical-b": frozenset({"thirtysix-typical-b"}),
    "thirtysix-whenever-b": frozenset({"thirtysix-whenever-b"}),
    "thirtyseven-sharp": frozenset({"thirtyseven-sharp"}),
    "thirtyseven-whenever": frozenset({"thirtyseven-whenever"}),
    "thirtyseven": frozenset({"thirtyseven"}),
    "thirtyseven-typical-b": frozenset({"thirtyseven-typical-b"}),
    "thirtyseven-whenever-b": frozenset({"thirtyseven-whenever-b"}),
    "thirtyeight-sharp": frozenset({"thirtyeight-sharp"}),
    "thirtyeight-whenever": frozenset({"thirtyeight-whenever"}),
    "thirtyeight": frozenset({"thirtyeight"}),
    "thirtyeight-typical-b": frozenset({"thirtyeight-typical-b"}),
    "thirtyeight-whenever-b": frozenset({"thirtyeight-whenever-b"}),
    "thirtynine-sharp": frozenset({"thirtynine-sharp"}),
    "thirtynine-whenever": frozenset({"thirtynine-whenever"}),
    "thirtynine": frozenset({"thirtynine"}),
    "thirtynine-typical-b": frozenset({"thirtynine-typical-b"}),
    "thirtynine-whenever-b": frozenset({"thirtynine-whenever-b"}),
    "fortythree-sharp": frozenset({"fortythree-sharp"}),
    "fortythree-whenever": frozenset({"fortythree-whenever"}),
    "fortythree": frozenset({"fortythree"}),
    "fortythree-typical-b": frozenset({"fortythree-typical-b"}),
    "fortythree-whenever-b": frozenset({"fortythree-whenever-b"}),
    "fortyfour-sharp": frozenset({"fortyfour-sharp"}),
    "fortyfour-whenever": frozenset({"fortyfour-whenever"}),
    "fortyfour": frozenset({"fortyfour"}),
    "fortyfour-typical-b": frozenset({"fortyfour-typical-b"}),
    "fortyfour-whenever-b": frozenset({"fortyfour-whenever-b"}),
    "fortyfive-sharp": frozenset({"fortyfive-sharp"}),
    "fortyfive-whenever": frozenset({"fortyfive-whenever"}),
    "fortyfive": frozenset({"fortyfive"}),
    "fortyfive-typical-b": frozenset({"fortyfive-typical-b"}),
    "fortyfive-whenever-b": frozenset({"fortyfive-whenever-b"}),
    "fortysix-sharp": frozenset({"fortysix-sharp"}),
    "fortysix-whenever": frozenset({"fortysix-whenever"}),
    "fortysix": frozenset({"fortysix"}),
    "fortysix-typical-b": frozenset({"fortysix-typical-b"}),
    "fortysix-whenever-b": frozenset({"fortysix-whenever-b"}),
    "fifty-sharp": frozenset({"fifty-sharp"}),
    "fifty-whenever": frozenset({"fifty-whenever"}),
    "fifty": frozenset({"fifty"}),
    "fifty-typical-b": frozenset({"fifty-typical-b"}),
    "fifty-whenever-b": frozenset({"fifty-whenever-b"}),
    "fiftyone-sharp": frozenset({"fiftyone-sharp"}),
    "fiftyone-whenever": frozenset({"fiftyone-whenever"}),
    "fiftyone": frozenset({"fiftyone"}),
    "fiftyone-typical-b": frozenset({"fiftyone-typical-b"}),
    "fiftyone-whenever-b": frozenset({"fiftyone-whenever-b"}),
    "fiftytwo-sharp": frozenset({"fiftytwo-sharp"}),
    "fiftytwo-whenever": frozenset({"fiftytwo-whenever"}),
    "fiftytwo": frozenset({"fiftytwo"}),
    "fiftytwo-typical-b": frozenset({"fiftytwo-typical-b"}),
    "fiftytwo-whenever-b": frozenset({"fiftytwo-whenever-b"}),
    "fiftythree-sharp": frozenset({"fiftythree-sharp"}),
    "fiftythree-whenever": frozenset({"fiftythree-whenever"}),
    "fiftythree": frozenset({"fiftythree"}),
    "fiftythree-typical-b": frozenset({"fiftythree-typical-b"}),
    "fiftythree-typical-c": frozenset({"fiftythree-typical-c"}),
    "fiftythree-whenever-b": frozenset({"fiftythree-whenever-b"}),
    "makers-typical": frozenset({"makers-typical"}),
    "makers-sharp": frozenset({"makers-sharp"}),
    "makers-whenever": frozenset({"makers-whenever"}),
}
NIGHTLY_ONLY = frozenset({"twentyfive-sharp", "twentyfive", "twentyseven-sharp", "twentyseven", "twentynine-sharp",
                          "twentynine", "thirty-sharp", "thirty", "thirtyone-sharp",
                          "thirtyone", "thirtythree-sharp", "thirtythree", "thirtythree-typical-b", "thirtythree-whenever-b",
                          "thirtysix-sharp", "thirtysix", "thirtysix-typical-b", "thirtysix-whenever-b",
                          "thirtyseven-sharp", "thirtyseven", "thirtyseven-typical-b", "thirtyseven-whenever-b",
                          "thirtyeight-sharp", "thirtyeight", "thirtyeight-typical-b", "thirtyeight-whenever-b",
                          "thirtynine-sharp", "thirtynine", "thirtynine-typical-b", "thirtynine-whenever-b",
                          "fortythree-sharp", "fortythree", "fortythree-typical-b", "fortythree-whenever-b",
                          "fortyfour-sharp", "fortyfour", "fortyfour-typical-b", "fortyfour-whenever-b",
                          "fortyfive-sharp", "fortyfive", "fortyfive-typical-b", "fortyfive-whenever-b",
                          "fortysix-sharp", "fortysix", "fortysix-typical-b", "fortysix-whenever-b",
                          "fifty-sharp", "fifty", "fifty-typical-b", "fifty-whenever-b",
                          "fiftyone-sharp", "fiftyone", "fiftyone-typical-b", "fiftyone-whenever-b",
                          "fiftytwo-sharp", "fiftytwo", "fiftytwo-typical-b", "fiftytwo-whenever-b",
                          "fiftythree-sharp", "fiftythree", "fiftythree-typical-b", "fiftythree-typical-c",
                          "fiftythree-whenever-b"})
"""The shards a pull request's slice does not play: the shard's wall time, as the last nightly measured it, plus the slice
job's 26 s of setup and 10% margin, is over `playthrough-slice`'s 6 minutes. A shard's wall time is the SUM of the builds
and heavy calls of its longest xdist loadgroup (`--dist loadgroup` puts every test of one play in one worker, one after
another), not its slowest play or test, and with more loadgroups than the job's four workers the groups queue. Last
measured (#540): day twenty-five's typical shard 490 s and its sharp 612 s, against the ~334 s a slice job has after
setup. Day twenty-seven's typical and sharp shards are here unmeasured, split as day twenty-five's were, since each plays
on from the chapter before's end with the same tests; the first nightly to play them gives their wall time. Day
twenty-nine's, day thirty's, day thirty-one's and day thirty-three's are the same, unmeasured, and their goals and inputs walks read the whole game's history. Day
thirty-three's typical shard took 1598 s (the day-thirty-three checks 538 s, the three readouts about 850 s, each play built once at about 335 s) and timed out at 30 minutes
on a slow runner, so its goals walk, which builds the play, and its pacing and visit readouts are in `thirtythree-typical-b`; its whenever shard took 1165 s, its goals walk and readouts in `thirtythree-whenever-b`. A test's setup counts toward pytest's 600 s ceiling; a full run reads each chapter's own saved end (tests/weektwo/routes.py `own_end`), so a -b shard's readouts pay no build. Day thirty-six's,
thirty-seven's, thirty-eight's, thirty-nine's, forty-three's, forty-four's, forty-five's, forty-six's, fifty's, fifty-one's, fifty-two's and fifty-three's shards are split the same way, unmeasured, since the goals walk and the pacing readouts moved to it with the edge of
written content; the three-day edge check of the edge chapter, day fifty-three, has `fiftythree-typical-c` to itself (about 8 minutes on nightly
46532153480's figures for day forty-four's, against 19 beside the chapter's other typical tests). The nightly
plays these. A shard leaves the set by being split or sped up, never by a longer timeout; the 6 minutes
is what tests/tools/test_ci_budget.py's 10 leaves after `changes`, `slice` and `ci-ok`."""
WHOLE_GAME = frozenset({"makers-typical", "makers-sharp", "makers-whenever"})
"""The shards whose readouts read the whole game, not one chapter: a pull request's smoke plan plays them from the start where
the change is one every chapter reads (tools/pr_plan.py `whole_game`, CI's `playthrough-whole-game`, one job per shard),
since no chapter's slice does. They play from the start because the base's saved ends are older than the change, so a play
is its whole chain (week one to day twelve) plus its readout, and a job's wall time is its play's, not the saved-ends 136 s
the nightly measures. One route per shard, since a route's test is one play that cannot be split: with the three routes
in one job its test calls took 280-412 s (#586) and the job 7.5-8 minutes of its 8, three plays on a runner's four vCPUs;
alone, a play ran about 1.5 times as fast as with the other two on four vCPUs of two cores, each test about 70% chain and
30% readout.
A job waits on `changes` alone, which leaves it 8 minutes in the 10-minute chain, where a `playthrough-slice` job after
`slice` has 6."""
ENV = "WEEKTWO_SHARD"
SLICE = "WEEKTWO_SLICE"
FILES = "WEEKTWO_FILES"
SMOKE = "smoke"
WEEK_TWO = Path(__file__).resolve().parents[1] / "tests" / "weektwo"
REPO = WEEK_TWO.parents[2]
ARGS = ["tests/weektwo"]
SELECT = ("-m", "playthrough")


def shard_of(play: tuple[str, str] | None, named: str | None = None) -> str | None:
    """The shard a test reading `play` runs in, or None when no shard names it. `named` is the test's own
    `weektwo_shard` marker, which overrides its play."""
    if named is not None:
        return named if named in SHARDS else None
    keys = ("-".join(play), play[0]) if play is not None else (NO_PLAY,)
    for key in keys:
        found = [name for name, held in SHARDS.items() if key in held]
        if found:
            return found[0]
    return None


def shards_of_chapter(chapter: str) -> list[str]:
    """The shards that play `chapter`: those holding the chapter itself or one of its routes."""
    return [name for name, held in SHARDS.items() if any(k == chapter or k.startswith(chapter + "-") for k in held)]


def chapters_of(shard: str) -> set[str]:
    """The chapters whose plays `shard` holds (its keys are a chapter or "chapter-route"); NO_PLAY is none."""
    return {k.split("-")[0] for k in SHARDS[shard] if k != NO_PLAY}


def slice_shards(chapters: list[str], all_shards: bool) -> tuple[list[str], list[str]]:
    """(the shards a slice plays, the ones it leaves to the nightly): those of each touched chapter, or every shard when a
    week-two test file changed, since which shard a file's tests are in is known only by collecting."""
    wanted = list(SHARDS) if all_shards else [n for c in chapters for n in shards_of_chapter(c)]
    return [n for n in wanted if n not in NIGHTLY_ONLY], [n for n in wanted if n in NIGHTLY_ONLY]


def chosen() -> str | None:
    """The shard this session runs (ENV), None for all of them."""
    name = os.environ.get(ENV) or None
    if name is not None and name not in SHARDS:
        raise pytest.UsageError(f"{ENV}={name!r} is not a week-two shard: {sorted(SHARDS)}")
    return name


def sliced() -> frozenset[str] | None:
    """The chapters of this session's slice (SLICE), {SMOKE} for the smoke, None for no slice."""
    names = [n for n in os.environ.get(SLICE, "").split(",") if n]
    return frozenset(names) if names else None


def files() -> frozenset[Path]:
    return frozenset((REPO / f).resolve() for f in os.environ.get(FILES, "").split(",") if f)


def in_week_two(item: pytest.Item) -> bool:
    return WEEK_TWO in item.path.parents


class Placer:
    """A pytest plugin: collects once and records the play and `weektwo_shard` marker each selected test reads, which
    `shard_of` turns into a shard just as the conftest's `keep_shard` does, so the check agrees with a real shard run
    without collecting once per shard."""

    def __init__(self) -> None:
        self.placed: dict[str, tuple[tuple[str, str] | None, str | None]] = {}

    def pytest_collection_finish(self, session: pytest.Session) -> None:
        week_two = next(p for p in session.config.pluginmanager.get_plugins() if hasattr(p, "play_of"))
        for item in session.items:
            if in_week_two(item):
                self.placed[item.nodeid] = (week_two.play_of(item), week_two.named_shard(item))


def placed() -> dict[str, tuple[tuple[str, str] | None, str | None]]:
    """Each week-two playthrough test's (play, `weektwo_shard` marker), from one collection."""
    for name in (ENV, SLICE, FILES):
        os.environ.pop(name, None)
    placer = Placer()
    with contextlib.redirect_stdout(io.StringIO()) as listing:
        code = pytest.main(["--collect-only", "-q", *SELECT, *ARGS], plugins=[placer])
    if code != 0 or not placer.placed:
        sys.exit(f"collection failed (exit {code}, {len(placer.placed)} tests):\n{listing.getvalue()[-2000:]}")
    return placer.placed


def check(reads: dict[str, tuple[tuple[str, str] | None, str | None]] | None = None) -> int:
    picked = {node: shard_of(*read) for node, read in (placed() if reads is None else reads).items()}
    held: dict[str, list[str]] = {}
    for name, keys in SHARDS.items():
        for key in keys:
            held.setdefault(key, []).append(name)
    counts = {name: sum(1 for shard in picked.values() if shard == name) for name in SHARDS}
    print(f"week two: {len(picked)} tests; " + ", ".join(f"{name} {n}" for name, n in counts.items()))
    missing = sorted(node for node, shard in picked.items() if shard is None)
    twice = sorted(key for key, names in held.items() if len(names) > 1)
    empty = sorted(name for name, n in counts.items() if n == 0)
    for label, nodes in (("in no shard", missing), ("key held by more than one shard", twice), ("shard selects no test", empty)):
        for node in nodes[:10]:
            print(f"{label}: {node} {held.get(node, [])}")
    unknown = sorted((NIGHTLY_ONLY | WHOLE_GAME) - set(SHARDS))
    for name in unknown:
        print(f"NIGHTLY_ONLY or WHOLE_GAME names no shard: {name}")
    return 1 if missing or twice or empty or unknown else 0


if __name__ == "__main__":
    if sys.argv[1:] != ["--check"]:
        sys.exit(__doc__)
    failed = check()
    if failed:
        sys.exit(failed)
    print("matrix=" + json.dumps(list(SHARDS)))
