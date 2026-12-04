"""The full run's groups (tools/full_run/groups.py): no rebased or readings part, and no week-two shard, starts before the
rank that writes what it reads has run, each starts at the first group that can, and the workflow has the group jobs
the plan feeds, each needing what its group waits on."""
import copy
from pathlib import Path
from typing import Any

import yaml

from tests.tools.test_ci_budget import CI, needs
from tests.weektwo import keys, rebased
from tools import saves_plan, weektwo_shards
from tools.full_run import groups as saves_groups
from tools.full_run.groups import GATES, UNREAD_GROUP, Groups
from tools.saves_plan import Plan


def jobs() -> dict[str, dict[str, Any]]:
    return dict(yaml.safe_load(Path(CI).read_text())["jobs"])


def test_the_workflow_has_a_job_per_group_needing_its_rank_and_every_group_before_it():
    found = jobs()
    afters = [f"chapter-saves-after-{k}" for k in GATES]
    weeks = [f"playthrough-week-two-{k}" for k in (*GATES, UNREAD_GROUP)]
    assert not [n for n in found if n.startswith(("chapter-saves-after-", "playthrough-week-two")) and n not in (*afters, *weeks)]
    for k, name in zip(GATES, afters):
        assert needs(found[name]) == ["saves-plan", f"chapter-saves-link-{k}"], name
        assert f"outputs.after{k})" in found[name]["strategy"]["matrix"]["part"] and f"after{k}" in found["saves-plan"]["outputs"]
    for k, name in zip((*GATES, UNREAD_GROUP), weeks):
        wanted = {"saves-plan", "shards-cover", "chapter-saves", *(f"chapter-saves-after-{g}" for g in GATES
                                                                     if k == UNREAD_GROUP or g <= int(k))}
        wanted |= {"chapter-saves-readings-unread"} if k == UNREAD_GROUP else {f"chapter-saves-link-{k}"}
        assert set(needs(found[name])) == wanted, name
        out = "weektwo_unread" if k == UNREAD_GROUP else f"weektwo{k}"
        assert f"outputs.{out})" in found[name]["strategy"]["matrix"]["shard"] and out in found["saves-plan"]["outputs"]
    for name in (*afters, *weeks):
        assert found[name]["strategy"]["max-parallel"] == saves_groups.MAX_PARALLEL, name


def guarded(steps: list[dict[str, Any]], leg: str) -> bool:
    return bool(steps) and all(f"matrix.{leg} != '{saves_plan.IDLE}'" in str(step.get("if", "")) for step in steps)


def test_a_groups_idle_leg_skips_every_step_and_the_check_sees_one_that_does_not():
    """A group no part or shard joins runs one IDLE leg; WEEKTWO_SHARD=idle fails a pytest run rather than running every
    shard, so a step that missed its guard goes red."""
    found = jobs()
    for k in (*GATES, UNREAD_GROUP):
        assert guarded(found[f"playthrough-week-two-{k}"]["steps"], "shard"), k
    for k in GATES:
        assert guarded(found[f"chapter-saves-after-{k}"]["steps"], "part"), k
    assert not guarded([*found["chapter-saves-after-3"]["steps"], {"uses": "actions/upload-artifact@v4"}], "part")
    assert not guarded([{"if": "always()"}], "shard")


UNREAD_NEED = -1
"""A need only the unread group meets: the newest chapters' readings, or every chapter's saves."""


def needs_of(p: Plan, g: Groups, shards: dict[str, str | None]) -> dict[str, tuple[int | str, int]]:
    """Each part's and shard's group and the rank after which everything it reads is written, derived from the links
    here rather than by the planner: a part reads typical's ends of its chapters (or the latest before each on typical's
    chain); a shard every route's ends up to its chapter and every part holding a chapter up to it, at that part's group;
    a shard reading the newest chapters' readings or every chapter needs UNREAD_NEED."""
    order = list(keys.ORDER)

    def upto(route: str, chapter: str) -> int:
        i = order.index(chapter)
        return max((link.rank for link in p.links if link.route == route for c in link.chapters if order.index(c) <= i), default=0)

    chapters = {**{x.part: list(x.chapters) for x in p.rebased}, **{r.part: [s[0] for s in r.spans] for r in p.readings}}
    where = {part: k for k, parts in g.after.items() for part in parts}
    out: dict[str, tuple[int | str, int]] = {part: (k, max(upto("typical", c) for c in chapters[part])) for part, k in where.items()}
    newest = min(order.index(s[0]) for r in p.readings_unread for s in r.spans)
    routes = {link.route for link in p.links}
    for k, names in g.weektwo.items():
        for shard in names:
            last = shards[shard]
            if last is None or order.index(last) >= newest:
                out[shard] = (k, UNREAD_NEED)
                continue
            i = order.index(last)
            held = [where[part] for part, cs in chapters.items() if any(order.index(c) <= i for c in cs)]
            out[shard] = (k, max([upto(r, last) for r in routes] + held))
    return out


def early(found: dict[str, tuple[int | str, int]]) -> list[str]:
    """The parts and shards whose group starts before what they read is written."""
    return sorted(name for name, (k, need) in found.items()
                  if k != UNREAD_GROUP and (need == UNREAD_NEED or int(k) < need))


def today_shards() -> dict[str, str | None]:
    return {s: weektwo_shards.through(s) for s in weektwo_shards.SHARDS}


def test_every_part_and_shard_is_in_one_group_and_every_group_has_a_leg():
    p = saves_plan.today()
    g = saves_groups.today(p)
    parts = [x for k in GATES for x in g.after[k]]
    assert sorted(parts) == sorted([x.part for x in p.rebased] + [r.part for r in p.readings]) and len(set(parts)) == len(parts)
    shards = [s for names in g.weektwo.values() for s in names]
    assert sorted(shards) == sorted(weektwo_shards.SHARDS) and len(set(shards)) == len(shards)
    found = saves_groups.matrix(g)
    assert set(found["after"]) == {str(k) for k in GATES}
    assert set(found["weektwo"]) == {*found["after"], UNREAD_GROUP}
    assert all(found["after"].values()) and all(found["weektwo"].values())
    assert [k for k, v in found["after"].items() if v == [saves_plan.IDLE]] == [str(k) for k in GATES if not g.after[k]]


def test_no_part_or_shard_starts_before_what_it_reads_is_written_and_each_starts_at_the_first_group_that_can():
    p = saves_plan.today()
    found = needs_of(p, saves_groups.today(p), today_shards())
    assert early(found) == []
    for name, (k, need) in found.items():
        first = UNREAD_GROUP if need == UNREAD_NEED else next(gate for gate in GATES if gate >= need)
        assert k == first, (name, k, need)
    assert len({k for k, _ in found.values()}) >= 3, "the control: today's work spreads over several groups"


def test_a_part_or_shard_planted_one_group_early_is_caught():
    p = saves_plan.today()
    g = saves_groups.today(p)
    shards = today_shards()
    after = copy.deepcopy(g.after)
    k = next(gate for gate in GATES[1:] if after[gate])
    name = after[k].pop(0)
    after[GATES[GATES.index(k) - 1]].append(name)
    assert name in early(needs_of(p, Groups(after, g.weektwo), shards)), name
    weektwo = copy.deepcopy(g.weektwo)
    k = next(gate for gate in GATES[1:] if weektwo[gate])
    name = weektwo[k].pop(0)
    weektwo[GATES[GATES.index(k) - 1]].append(name)
    assert name in early(needs_of(p, Groups(g.after, weektwo), shards)), name
    moved = copy.deepcopy(g.weektwo)
    name = moved[UNREAD_GROUP].pop(0)
    moved[GATES[-1]].append(name)
    assert name in early(needs_of(p, Groups(g.after, moved), shards))


def test_a_shard_waits_for_a_part_that_spans_its_chapter_and_a_later_one():
    """A readings part can hold a chapter's last span and the next chapter's first; a shard of a chapter between reads the
    earlier chapter's readings, so it waits for that part's group, not just for its own chapter's ends."""
    link = saves_plan.Link
    links = (link("typical-1", "typical", ("a",), 3, "", 60), link("typical-2", "typical", ("b",), 6, "typical-1", 60),
             link("typical-3", "typical", ("c",), 9, "typical-2", 60))
    spanning = saves_plan.Reading("readings-a-0", (("a", 0, None), ("c", 0, None)), 60)
    p = Plan(links, (), (spanning,))
    g = saves_groups.groups(p, ["a", "b", "c"], {"a": "a", "b": "b"})
    assert g.after[9] == ["readings-a-0"]
    assert "b" in g.weektwo[9] and "a" in g.weektwo[9], g.weektwo


def test_a_shard_reads_through_its_chapters_and_the_rebased_saves_its_tests_read_and_the_whole_game_ones_every_chapter():
    from tests.weektwo.checks.chapter_checks import rebased_in
    order = list(keys.ORDER)
    for shard in weektwo_shards.SHARDS:
        last = weektwo_shards.through(shard)
        if weektwo_shards.NO_PLAY in weektwo_shards.SHARDS[shard] or shard in weektwo_shards.WHOLE_GAME:
            assert last is None, shard
            continue
        assert last is not None
        own = weektwo_shards.chapters_of(shard)
        read = own | {c for c in rebased.OLD if rebased_in(c) in own}
        assert all(order.index(c) <= order.index(last) for c in read) and last in read, shard
    assert weektwo_shards.through(weektwo_shards.NO_PLAY_SHARD) is None
