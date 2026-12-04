"""The full run's groups: when each job that reads the links' saved ends may start (tools/saves_plan.py plans the links).

The links write the chapters' ends rank by rank, oldest chapter first, and GitHub's job graph is static, so the jobs that
read the ends run in groups, each waiting on a fixed rank (GATES): `chapter-saves-after-k` runs the rebased and readings
parts, `playthrough-week-two-k` the week-two shards, both after `chapter-saves-link-k`. A part or shard joins the first
group whose rank has written everything it reads, so a chapter's work runs while the later links still play.
"""
from dataclasses import dataclass
from typing import Any

from tools.saves_plan import IDLE, RANKS, Plan

GATES = (3, 6, 9, 12, 15, RANKS)
"""The ranks a group waits on: `chapter-saves-after-k` and `playthrough-week-two-k` need `chapter-saves-link-k`. The last
is the last rank, so a plan whose chains lengthen still has a group after every link."""
UNREAD_GROUP = "unread"
"""The week-two group after `chapter-saves-readings-unread`: the shards that read the newest chapters' readings, or that
read every chapter (tools/weektwo_shards.py `through` gives None)."""
MAX_PARALLEL = 17
"""Each group job's `strategy.max-parallel`: the 20 jobs the account runs at once (the most a full run has run) less a
runner for each route's link, so one group's legs leave the next rank a runner instead of a place in the queue behind them."""


@dataclass(frozen=True)
class Groups:
    after: dict[int, list[str]]
    """Gate rank -> the rebased and readings parts `chapter-saves-after-<rank>` runs."""
    weektwo: dict[int | str, list[str]]
    """Gate rank, or UNREAD_GROUP -> the week-two shards `playthrough-week-two-<rank>` runs."""


def end_ranks(p: Plan, order: list[str]) -> dict[str, dict[str, int]]:
    """route -> chapter -> the rank whose link writes the route's end of the chapter, or of the latest chapter before it
    on the route's chain (a chapter played in pieces at its last piece); 0 where the chain has none yet."""
    done = {(link.route, c): link.rank for link in p.links for c, (i, n) in link.items() if i == n}
    out: dict[str, dict[str, int]] = {}
    for route in dict.fromkeys(link.route for link in p.links):
        k = 0
        row: dict[str, int] = {}
        for c in order:
            row[c] = k = max(k, done.get((route, c), 0))
        out[route] = row
    return out


def gate(rank: int) -> int:
    """The first gate at or after `rank` (the last gate past them all: the plan then has more ranks than the workflow,
    which saves_plan.problems reports)."""
    return next((g for g in GATES if g >= rank), GATES[-1])


def groups(p: Plan, order: list[str], shards: dict[str, str | None]) -> Groups:
    """Each rebased and readings part in the first group after the rank that writes typical's ends of its chapters (what
    tools/chapter_saves.py loads), and each week-two shard (`shards`: name -> the latest chapter in `order` whose saves it
    reads, None for every chapter) in the first group after which every route's ends and every part's files up to that
    chapter are written; the shards reading the newest chapters' readings (`readings_unread`) in UNREAD_GROUP."""
    ranks = end_ranks(p, order)
    typical = ranks.get("typical", {c: 0 for c in order})
    ready = {c: gate(max((row[c] for row in ranks.values()), default=0)) for c in order}
    after: dict[int, list[str]] = {g: [] for g in GATES}
    jobs = [(g.part, g.chapters) for g in p.rebased] + [(r.part, tuple(s[0] for s in r.spans)) for r in p.readings]
    for part, chapters in jobs:
        k = gate(max(typical[c] for c in chapters))
        after[k].append(part)
        ready.update({c: max(ready[c], k) for c in chapters})
    newest = min((order.index(s[0]) for r in p.readings_unread for s in r.spans), default=len(order))
    through: dict[str, int] = {}
    k = 0
    for c in order:
        through[c] = k = max(k, ready[c])
    weektwo: dict[int | str, list[str]] = {**{g: [] for g in GATES}, UNREAD_GROUP: []}
    for shard, last in shards.items():
        weektwo[UNREAD_GROUP if last is None or order.index(last) >= newest else through[last]].append(shard)
    return Groups(after, weektwo)


def today(p: Plan) -> Groups:
    """The groups for `p` (saves_plan.today()) and today's week-two shards (tools/weektwo_shards.py, collecting no test)."""
    from tests.weektwo.keys import ORDER
    from tools import weektwo_shards
    return groups(p, list(ORDER), {s: weektwo_shards.through(s) for s in weektwo_shards.SHARDS})


def matrix(g: Groups) -> dict[str, Any]:
    """What CI reads: each group's parts and shards, IDLE where a group has none, so every group's job runs and passes."""
    return {"after": {str(k): parts or [IDLE] for k, parts in g.after.items()},
            "weektwo": {str(k): shards or [IDLE] for k, shards in g.weektwo.items()}}
