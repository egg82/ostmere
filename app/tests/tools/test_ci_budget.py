"""A pull request's CI stays inside its budget (docs/engineering.md, "Scope and test budget"): the longest chain of jobs a
pull request waits on, each at its `timeout-minutes`, is at most BUDGET_MIN. A job added to ci.yml must say which set it is
in, so a new job cannot join the pull-request path unseen; a timeout is the job's budget, and a job that outgrows it goes red.
Only main releases: a push to reset runs CI, and its one image goes to a name of its own that the live site never takes."""
import re
from pathlib import Path
from typing import Any

import yaml

CI = Path(__file__).resolve().parents[3] / ".github" / "workflows" / "ci.yml"
BUDGET_MIN = 10
PULL_REQUEST = {"changes", "docs", "playthrough-smoke", "tests", "shards-cover", "mutant-plants", "engine-bench",
                "return-times", "pyright", "client", "app-image", "ci-ok"}
MAIN_ONLY = {"release", "scene-art-drift"}
RESET_ONLY = {"reset-image"}
ON_MAIN = "github.ref == 'refs/heads/main'"
Jobs = dict[str, dict[str, Any]]


def jobs() -> Jobs:
    loaded: dict[str, Any] = yaml.safe_load(CI.read_text())
    return loaded["jobs"]


def needs(job: dict[str, Any]) -> list[str]:
    found = job.get("needs", [])
    return [found] if isinstance(found, str) else list(found)


Chain = tuple[int, list[str]]
NONE: Chain = (0, [])


def critical_path(all_jobs: Jobs, within: set[str]) -> Chain:
    """The longest chain of `within` jobs by timeout minutes: (minutes, the chain). A job with no timeout is 360 minutes,
    GitHub's default."""
    def longest(name: str) -> Chain:
        job = all_jobs[name]
        before: list[Chain] = [longest(n) for n in needs(job) if n in within]
        first: Chain = max(before, default=NONE)
        return first[0] + int(job.get("timeout-minutes", 360)), [*first[1], name]
    chains: list[Chain] = [longest(n) for n in within]
    return max(chains, default=NONE)


def test_every_job_is_in_a_set_has_a_timeout_and_the_pull_request_path_fits_its_budget():
    found = jobs()
    sets = PULL_REQUEST | MAIN_ONLY | RESET_ONLY
    assert set(found) == sets, f"classify the job in tests/tools/test_ci_budget.py: {sorted(set(found) ^ sets)}"
    assert len(sets) == len(PULL_REQUEST) + len(MAIN_ONLY) + len(RESET_ONLY)
    assert [name for name, job in found.items() if "timeout-minutes" not in job] == []
    minutes, chain = critical_path(found, PULL_REQUEST)
    assert minutes <= BUDGET_MIN, f"a pull request waits {minutes} min on {' -> '.join(chain)}; the budget is {BUDGET_MIN}"


def test_the_pull_request_path_never_waits_on_a_job_of_one_branch():
    found = jobs()
    for name in PULL_REQUEST:
        assert not set(needs(found[name])) & (MAIN_ONLY | RESET_ONLY), name


def test_ci_ok_needs_every_pull_request_job():
    assert set(needs(jobs()["ci-ok"])) == PULL_REQUEST - {"ci-ok"}


def test_the_check_sees_a_chain_over_budget_and_a_job_with_no_timeout():
    found = jobs()
    slow = {**found, "tests": {**found["tests"], "timeout-minutes": BUDGET_MIN - 1}}
    assert critical_path(slow, PULL_REQUEST) == (BUDGET_MIN + 1, ["changes", "tests", "ci-ok"])
    bare = {**found, "pyright": {"needs": "changes"}}
    assert critical_path(bare, PULL_REQUEST)[0] > BUDGET_MIN
    assert critical_path(found, set()) == (0, [])


def test_a_push_to_reset_runs_ci_and_only_main_publishes():
    found: dict[Any, Any] = yaml.safe_load(CI.read_text())
    assert found[True]["push"]["branches"] == ["main", "reset"]   # YAML reads the key `on` as true
    assert ON_MAIN in found["env"]["PUBLISH"]
    for name in MAIN_ONLY:
        assert ON_MAIN in found["jobs"][name]["if"], name
    steps = found["jobs"]["app-image"]["steps"]
    logins = [step for step in steps if step.get("uses", "").startswith("docker/login-action")]
    assert logins and all(step["if"] == "env.PUBLISH == 'true'" for step in logins)
    [build] = [step for step in steps if step.get("uses", "").startswith("docker/build-push-action")]
    assert "push=${{ env.PUBLISH }}" in build["with"]["outputs"]


def reset_problems(job: dict[str, Any]) -> list[str]:
    """What would let a push outside `reset`, or a name the live site takes, through the job that pushes the new game's image."""
    out = [f"runs without {w}" for w in ("github.event_name == 'push' && github.ref == 'refs/heads/reset'", "needs.ci-ok.result == 'success'")
           if w not in " ".join(job["if"].split())]
    pushes = [s["with"] for s in job["steps"] if s.get("uses", "").startswith("docker/build-push-action")]
    [named] = [s["run"] for s in job["steps"] if s.get("id") == "tag"]
    if [p["tags"] for p in pushes] != ["${{ env.GHCR_REPO }}:${{ steps.tag.outputs.tag }}"]:
        out.append("pushes under another name")
    if re.findall(r"tag=(\S+?)[$]", named) != ["reset-"] or "imagetools" in str(job):
        out.append("names a tag that isn't reset-")
    return out


def test_a_push_to_reset_pushes_one_image_under_a_name_the_live_site_never_takes():
    job = jobs()["reset-image"]
    assert reset_problems(job) == []
    text = yaml.safe_dump(job)
    for good, bad in (("heads/reset", "heads/main"), ("tag=reset-", "tag=main-"), (":${{ steps.tag.outputs.tag }}", ":dev")):
        assert good in text and reset_problems(yaml.safe_load(text.replace(good, bad))), bad


def test_the_nightly_reports_against_the_same_budget():
    nightly = CI.with_name("nightly.yml").read_text()
    assert re.findall(r"ci_health\.py .*--budget-min (\d+)", nightly) == [str(BUDGET_MIN)]
