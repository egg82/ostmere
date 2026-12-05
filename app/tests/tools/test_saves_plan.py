"""The full run's chapter-save jobs are planned from measured cost (tools/saves_plan.py, tools/ci_costs.json): every planned
job's predicted time fits its cap with the margin, a chapter added re-splits the plan with no list to edit, and the workflow
runs what the plan can produce."""
import copy
from pathlib import Path
from typing import Any

import yaml

from tests.tools.test_ci_budget import CI, needs
from tests.weektwo import keys, rebased
from tests.weektwo.routes import CHAPTERS, SAVED, UNREAD
from tools import saves_plan
from tools.full_run import groups as saves_groups
from tools.saves_plan import Plan, plan, problems

NEW = "planted"


def chain(route: str) -> list[str]:
    """The chapters whose end the route's links write: each a later chapter plays on from, and the unread ones."""
    return [c for c in keys.ORDER if route in SAVED.get(c, ()) or route in UNREAD.get(c, ())]


def today_inputs() -> tuple[dict[str, Any], dict[str, list[str]], list[str], list[str]]:
    table = saves_plan.load()
    chains = {route: chain(route) for route in table["ends"]}
    return table, chains, [c for c in keys.ORDER if c in rebased.OLD], list(CHAPTERS)


def written(links: tuple[saves_plan.Link, ...], route: str) -> list[str]:
    """The chapters the route's links finish, in order: a chapter played in pieces counts once, at its last piece."""
    return [c for link in links if link.route == route for c, (i, n) in link.items() if i == n]


def with_chapters(extra: int) -> Plan:
    """Today's plan with `extra` chapters planted after the last, none of them in the table."""
    table, chains, reb, reads = today_inputs()
    added = [f"{NEW}{i}" for i in range(extra)]
    return plan(table, {r: [*c, *added] for r, c in chains.items()}, [*reb, *added], [*reads, *added])


def with_measured_chapters(extra: int) -> Plan:
    """Today's plan with `extra` chapters planted after the last, each with the rows a chapter ships: the costliest measured
    chapter's end per route, rebased save and readings row."""
    table, chains, reb, reads = today_inputs()
    grown = copy.deepcopy(table)
    added = [f"{NEW}{i}" for i in range(extra)]
    for c in added:
        for by in grown["ends"].values():
            by[c] = max(by.values())
        grown["rebased"][c] = max(table["rebased"].values())
        grown["readings"][c] = copy.deepcopy(max(table["readings"].values(), key=lambda r: r["setup_s"] + sum(r["steps_s"])))
    return plan(grown, {r: [*c, *added] for r, c in chains.items()}, [*reb, *added], [*reads, *added])


def over_target(p: Plan) -> set[str]:
    return {part for part, s in p.jobs() if s > (saves_plan.LONE_MAX_S if part in p.lone() else saves_plan.TARGET_S)}


def test_every_planned_job_is_predicted_within_its_cap_less_the_margin():
    found = saves_plan.today()
    assert len(found.jobs()) > 10, "the plan holds the links, rebased groups and readings parts"
    assert problems(found) == []
    cap_s = saves_plan.CAP_MIN * 60
    lone = found.lone()
    assert lone, "the control: a chapter is planned alone"
    assert all(s <= (saves_plan.LONE_MAX_S if part in lone else saves_plan.TARGET_S) < cap_s for part, s in found.jobs())
    assert saves_plan.TARGET_S <= cap_s - saves_plan.MARGIN_MIN * 60


def test_the_check_sees_a_job_over_the_target_and_chains_over_the_ranks():
    """A rebased save dearer than a whole job cannot be split: it is reported, not hidden in a job that times out. An end
    as dear is played in pieces instead, so it is not reported."""
    table, chains, reb, reads = today_inputs()
    dear = copy.deepcopy(table)
    dear["rebased"]["eight"] = saves_plan.LONE_MAX_S
    over = problems(plan(dear, chains, reb, reads))
    assert len(over) == 1 and over[0].startswith("rebased-eight "), over
    dear = copy.deepcopy(table)
    dear["ends"]["typical"]["eight"] = saves_plan.LONE_MAX_S
    assert problems(plan(dear, chains, reb, reads)) == []
    longer = {r: [c for _ in range(saves_plan.RANKS * 4) for c in chs] for r, chs in chains.items()}
    assert any("ranks" in line for line in problems(plan(table, longer, reb, reads)))


def test_a_chapter_added_re_splits_the_plan_and_every_job_still_fits():
    """Chapters added with their rows (test_today_every_chapter_is_measured... holds every chapter to one): one with no row
    is planned at the unmeasured figures, which need not fit a job (the test below)."""
    base, grown = saves_plan.today(), with_measured_chapters(6)
    assert grown.estimated == ()
    assert problems(grown) == []
    assert len(grown.links) > len(base.links) or grown.ranks() > base.ranks() or len(grown.rebased) > len(base.rebased)
    assert len(grown.rebased) > len(base.rebased) and len(grown.readings) > len(base.readings)
    for route in {link.route for link in base.links}:
        assert written(grown.links, route) == chain(route) + [f"{NEW}{i}" for i in range(6)], route
    assert [c for g in grown.rebased for c in g.chapters][-6:] == [f"{NEW}{i}" for i in range(6)]


def test_a_chapter_added_far_enough_needs_a_link_the_workflow_lacks_and_says_so():
    found = with_chapters(60)
    assert found.ranks() > saves_plan.RANKS
    assert any("add a chapter-saves-link job" in line for line in problems(found))


def test_a_chapter_with_no_measurement_is_planned_at_the_unmeasured_figure_and_named():
    found = with_chapters(1)
    assert {f"ends:{r}:{NEW}0" for r in saves_plan.load()["ends"]} <= set(found.estimated)
    assert {f"rebased:{NEW}0", f"readings:{NEW}0"} <= set(found.estimated)
    base = saves_plan.today()
    assert sum(s for _, s in found.jobs()) > sum(s for _, s in base.jobs()), "an unmeasured chapter is never free"


def test_a_job_a_chapter_with_no_row_pushes_over_the_target_is_reported_not_assumed_to_fit():
    found = with_chapters(1)
    assert f"readings:{NEW}0" in found.estimated
    assert {line.split(" ")[0] for line in problems(found) if "target" in line} == over_target(found)
    table, chains, reb, reads = today_inputs()
    dear = copy.deepcopy(table)
    dear["unmeasured"]["readings"]["steps_s"] = [saves_plan.LONE_MAX_S]
    planted = plan(dear, chains, reb, [*reads, f"{NEW}0"])
    mine = {r.part for r in planted.readings if any(span[0] == f"{NEW}0" for span in r.spans)}
    assert mine & over_target(planted), "the control: an unmeasured step as dear as a whole job"
    assert mine & over_target(planted) <= {line.split(" ")[0] for line in problems(planted)}


def test_today_every_chapter_is_measured_and_the_table_names_no_chapter_the_code_lacks():
    table, chains, reb, reads = today_inputs()
    assert saves_plan.today().estimated == ()
    known = set(keys.ORDER)
    rows = {c for by in table["ends"].values() for c in by} | set(table["rebased"]) | set(table["readings"])
    assert rows <= known, sorted(rows - known)
    assert set(table["ends"]) == set(chains) and set(table["rebased"]) == set(reb) and set(table["readings"]) == set(reads)


def test_no_link_is_planned_for_a_route_the_workflows_own_job_writes():
    table = saves_plan.load()
    assert not set(saves_plan.FIXED_ROUTES) & (set(table["ends"]) | set(table["unmeasured"]["ends"]))
    parts = {part for part, _ in saves_plan.today().jobs()}
    assert not {p for p in parts if p.split("-")[0] in saves_plan.FIXED_ROUTES}
    assert any(r["part"] in saves_plan.FIXED_ROUTES for r in yaml.safe_load(CI.read_text())["jobs"]["chapter-saves"]["strategy"]["matrix"]["include"])


def test_no_measured_cost_is_zero_and_an_unmeasured_one_is_over_every_measured():
    table = saves_plan.load()
    ends = [s for by in table["ends"].values() for s in by.values()]
    steps = [s for row in table["readings"].values() for s in row["steps_s"]]
    assert ends and steps and min(ends) > 0 and min(steps) > 0 and min(table["rebased"].values()) > 0
    assert all(row["setup_s"] > 0 for row in table["readings"].values())
    for route, by in table["ends"].items():
        assert table["unmeasured"]["ends"][route] > max(by.values()), route
    assert table["unmeasured"]["rebased"] > max(table["rebased"].values())
    assert table["unmeasured"]["readings"]["setup_s"] > max(r["setup_s"] for r in table["readings"].values())
    assert max(table["unmeasured"]["readings"]["steps_s"]) > max(steps)


def test_the_links_write_the_unread_ends_too():
    """The ends no later chapter plays on from (routes.UNREAD) end their route's chain, so a dear one is cut into pieces
    like any other end."""
    today = saves_plan.today()
    for chapter, routes in UNREAD.items():
        for route in routes:
            assert written(today.links, route)[-1] == chapter, route


def pieces_of(p: Plan, route: str, chapter: str) -> list[tuple[saves_plan.Link, int, int]]:
    return [(link, i, n) for link in p.links if link.route == route
            for c, (i, n) in link.items() if c == chapter]


def test_an_end_that_could_not_grow_by_growth_within_the_lone_limit_is_played_in_pieces_over_consecutive_links():
    """Each piece is sized so GROWTH times its cost, with its link's overhead and load, still fits LONE_MAX_S; the pieces
    run in consecutive links, each after the one before, so the next starts from the state the piece before uploaded."""
    table, chains, reb, reads = today_inputs()
    over = int(table["job_overhead_s"])
    room = saves_plan.LONE_MAX_S - over - saves_plan.LINK_LOAD_S
    dear = copy.deepcopy(table)
    dear["ends"]["typical"]["eight"] = 3 * room
    found = pieces_of(plan(dear, chains, reb, reads), "typical", "eight")
    n = found[0][2]
    assert n >= 5 and [i for _, i, _ in found] == list(range(1, n + 1)) and all(m == n for _, _, m in found)
    links = [link for link, _, _ in found]
    assert all(b.after == a.part or a is b for a, b in zip(links, links[1:]))
    assert all(link.predicted_s <= saves_plan.TARGET_S for link in links)
    whole = pieces_of(plan(table, chains, reb, reads), "typical", "eight")
    assert [(i, n) for _, i, n in whole] == [(1, 1)], "the control: a cheap end is one piece"
    today = saves_plan.today()
    for link in today.links:
        for c, (i, n) in link.items():
            cost = saves_plan.piece_costs(table, link.route, c, over)[i - 1]
            assert len(saves_plan.piece_costs(table, link.route, c, over)) == n
            assert cost * saves_plan.GROWTH <= room, (link.part, c, cost)


def test_measured_pieces_set_the_pieces_and_one_too_dear_adds_a_piece_shaped_like_them():
    """A piece is an even share of game time, so more pieces than were measured take the measured shape (even within each
    measured share), not an even split of the cost: a dear second half stays dear. The figures are worked for room 835."""
    table = saves_plan.load()
    over = int(table["job_overhead_s"])
    room = saves_plan.LONE_MAX_S - over - saves_plan.LINK_LOAD_S
    assert room == 835
    grown = copy.deepcopy(table)
    grown["ends"]["typical"]["eight"] = 2 * (room // 2)
    grown["pieces"] = {"typical": {"eight": {"of": 2, "s": [room // 2, room // 2]}}}
    assert saves_plan.piece_costs(grown, "typical", "eight", over) == [room // 2, room // 2]
    grown["ends"]["typical"]["eight"] = room
    grown["pieces"]["typical"]["eight"]["s"] = [10, room - 10]
    assert saves_plan.piece_costs(grown, "typical", "eight", over) == [7, 279, 550]
    grown["ends"]["typical"]["eight"] = 800
    grown["pieces"]["typical"]["eight"]["s"] = [100, 300]
    assert saves_plan.piece_costs(grown, "typical", "eight", over) == [134, 267, 400], "scaled to an end dearer than its pieces"


def test_a_link_starts_from_the_link_before_and_every_rank_has_a_leg():
    found = saves_plan.matrix(saves_plan.today())
    assert len(found["ranks"]) == saves_plan.RANKS and all(found["ranks"])
    parts = {link.part: link for link in saves_plan.today().links}
    for rank, legs in enumerate(found["ranks"], 1):
        for leg in legs:
            if leg["part"] == "idle":
                assert leg == {"part": "idle", "names": "", "after": ""}
                continue
            assert parts[leg["part"]].rank == rank
            assert (leg["after"] == "") == (rank == 1) and (not leg["after"] or parts[leg["after"]].rank == rank - 1)


def test_each_readings_part_covers_a_chapters_steps_once_from_its_first_with_the_last_span_open():
    table = saves_plan.load()
    seen: dict[str, list[int]] = {}
    today = saves_plan.today()
    for part in (*today.readings, *today.readings_unread):
        for chapter, first, after in part.spans:
            stop = after if after is not None else saves_plan.heavy_count(table, chapter)
            seen.setdefault(chapter, []).extend(range(first, stop))
    assert {c: v for c, v in seen.items()} == {c: list(range(saves_plan.heavy_count(table, c))) for c in CHAPTERS}


def jobs() -> dict[str, dict[str, Any]]:
    return dict(yaml.safe_load(Path(CI).read_text())["jobs"])


def test_the_workflow_has_the_jobs_the_plan_feeds_and_gives_each_the_cap_the_plan_assumes():
    found = jobs()
    ranks = [f"chapter-saves-link-{k}" for k in range(1, saves_plan.RANKS + 1)]
    assert all(name in found for name in ranks)
    assert not [n for n in found if n.startswith("chapter-saves-link-") and n not in ranks]
    afters = [f"chapter-saves-after-{k}" for k in saves_groups.GATES]
    for name in (*ranks, *afters, "chapter-saves-readings-unread"):
        assert found[name]["timeout-minutes"] == saves_plan.CAP_MIN, name
    for k, name in enumerate(ranks, 1):
        assert needs(found[name]) == ["saves-plan", *([ranks[k - 2]] if k > 1 else [])], name
        assert f"outputs.rank{k})" in found[name]["strategy"]["matrix"]["include"]
        assert f"rank{k}" in found["saves-plan"]["outputs"]
    assert needs(found["chapter-saves-readings-unread"]) == ["saves-plan", "chapter-saves-unread"]
    assert "outputs.readings_unread)" in found["chapter-saves-readings-unread"]["strategy"]["matrix"]["part"]
    assert needs(found["chapter-saves-unread"]) == [ranks[-1]] and "chapter-saves-unread-part" not in found
    assert "readings_unread" in found["saves-plan"]["outputs"]
    for name in ("playthrough-week-one-saved", "publish-ends"):
        assert {ranks[-1], "chapter-saves-readings-unread", *afters} <= set(needs(found[name])), name


def test_the_newest_chapters_readings_run_in_parts_of_their_own_after_the_unread_part():
    today = saves_plan.today()
    unread = {c for c, names in UNREAD.items() if "typical" in names}
    after = {span[0] for part in today.readings_unread for span in part.spans}
    assert unread and after == unread
    assert not unread & {span[0] for part in today.readings for span in part.spans}


def rooted(run: str) -> bool:
    """Whether a write step's `run` writes a file at the saves root and lists it among the files it uploads."""
    wrote = run.find('"$ASHFALL_SAVES_ROOT/part-')
    listed = run[run.find("files<<EOF"):]
    return wrote >= 0 and ("part-" in listed or ("-newer" in listed and wrote < run.find("files<<EOF")))


def test_every_saves_upload_carries_a_file_at_the_saves_root_so_its_keys_land_in_their_directories():
    """upload-artifact roots an artifact at its files' deepest common directory, and the jobs after merge every
    chapter-saves-* artifact into the saves root: one key's files uploaded alone land at the root, where no chapter looks."""
    found: list[tuple[str, bool]] = []
    for name, job in jobs().items():
        steps: list[dict[str, Any]] = job.get("steps", [])
        for step in steps:
            given: dict[str, Any] = step.get("with") or {}
            if str(step.get("uses", "")).startswith("actions/upload-artifact") and \
                    str(given.get("name", "")).startswith("chapter-saves-"):
                found.append((name, rooted(next(s for s in steps if s.get("id") == "write")["run"])))
    assert len(found) >= 5 and [name for name, ok in found if not ok] == []
    assert not rooted('{ echo "files<<EOF"; python tools/chapter_saves.py --unread-files; echo EOF; }')


def test_an_idle_leg_skips_every_step_of_the_shared_steps_and_the_check_sees_one_that_does_not():
    steps = jobs()["chapter-saves-link-1"]["steps"]
    assert steps and all("env.NAMES != ''" in (step.get("if") or "") or step.get("if") == "env.AFTER != ''" for step in steps)
    loose = [*steps, {"uses": "actions/upload-artifact@v4"}]
    assert not all("env.NAMES != ''" in (step.get("if") or "") or step.get("if") == "env.AFTER != ''" for step in loose)
