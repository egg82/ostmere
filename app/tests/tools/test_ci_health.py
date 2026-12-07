"""tools/ci_health.py on responses captured from this repository's own runs (tests/fixtures/ci_health: `gh api` output as the
script reads it): the wall clock of its pull-request runs, the runs that passed on a rerun after failing a test job, and the
one issue per kind it opens or updates. The forge is a stub of `gh` that serves those files and records what it was asked."""
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest

from tools import ci_health

FIXTURES = Path(__file__).parent.parent / "fixtures" / "ci_health"
NOW = datetime(2026, 11, 26, 6, 0, tzinfo=timezone.utc)
TESTS = re.compile(r"^(tests|playthrough|chapter-saves)")
RERUN = 45733640625
"""The captured run whose first attempt failed `tests (c)` (a test killed by pytest-timeout) and whose second passed."""
FULL = 45652019545
"""The captured run that is served here as a full one (its `chapter-saves` job ran); every other run skipped them."""


class Stub:
    """`gh` over the captured files; issue commands are recorded, and `issue list` finds `existing` if given."""

    def __init__(self, existing: int | None = None, full: frozenset[int] = frozenset({FULL})) -> None:
        self.existing, self.full = existing, full
        self.issued: list[list[str]] = []
        self.pages: list[int] = []

    def job_page(self, run: int, page: int) -> str:
        """What `is_full`'s jq prints: the names of the jobs that ran, on page `page` of a run of 40 jobs (two pages); the full
        run's `chapter-saves` is on the second, so a reader that stops at the first page calls it a default run."""
        self.pages.append(page)
        ran = ["changes", "tests (a)"] + (["chapter-saves (x)"] if run in self.full and page == 2 else [])
        return json.dumps({"total": 40, "ran": ran})

    def __call__(self, args: list[str]) -> str:
        path = next((a for a in args if a.startswith("repos/")), "")
        if path.endswith("/actions/runs"):
            return (FIXTURES / "runs.jsonl").read_text()
        if (m := re.fullmatch(r"repos/o/r/actions/runs/(\d+)/attempts/(\d+)/jobs", path)) and "per_page=30" in args:
            return self.job_page(int(m[1]), int(next(a[5:] for a in args if a.startswith("page="))))
        if m := re.fullmatch(r"repos/o/r/actions/runs/(\d+)/attempts/(\d+)/jobs", path):
            return (FIXTURES / f"jobs-{m[1]}-{m[2]}.jsonl").read_text()
        if m := re.fullmatch(r"repos/o/r/actions/jobs/(\d+)/logs", path):
            return (FIXTURES / f"log-{m[1]}.txt").read_text()
        if args[:2] == ["issue", "list"]:
            return '[{"number": %d}]' % self.existing if self.existing else "[]"
        self.issued.append(args)
        return "https://github.com/o/r/issues/77\n" if args[:2] == ["issue", "create"] else ""


@pytest.fixture(autouse=True)
def no_pause(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ci_health, "PAUSE", 0)


def runs() -> list[ci_health.Run]:
    return ci_health.GitHub("o/r", Stub()).pr_runs(NOW.replace(day=19), "CI")


def test_a_run_is_its_created_to_updated_wall_clock_and_the_wanted_workflow():
    found = {r.id: r for r in runs()}
    assert len(found) == 9 and found[RERUN].attempt == 2 and found[RERUN].conclusion == "success"
    assert round(found[RERUN].wall_min, 1) == 10.2
    assert ci_health.GitHub("o/r", Stub()).pr_runs(NOW, "no such workflow") == []


def test_the_median_and_worst_are_of_the_successful_runs_only():
    stats = ci_health.median_worst(runs())
    assert stats is not None and (round(stats[0], 1), round(stats[1], 1)) == (36.8, 129.6)
    assert ci_health.median_worst([r for r in runs() if r.conclusion != "success"]) is None


def test_only_a_run_whose_first_attempt_failed_a_test_job_and_that_passed_later_is_a_rerun():
    found = ci_health.reruns(ci_health.GitHub("o/r", Stub()), runs(), TESTS)
    assert [(r.id, [j.name for j in jobs]) for r, jobs in found] == [(RERUN, ["tests (c)"])]
    # the other reruns that passed failed only `ci-ok` in their first attempt, the rest of it cancelled by a newer push
    assert {r.id for r in runs() if r.attempt > 1 and r.conclusion == "success"} == {RERUN, 45734977711, 45652019545}


def test_a_test_killed_by_the_timeout_and_a_failed_test_are_named():
    rerun = ci_health.GitHub("o/r", Stub()).failed_jobs(runs()[1], 1, TESTS)[0]
    assert ci_health.failing_tests(rerun.log) == \
        ["tests/opening/test_feature_effects.py::test_a_feature_carries_the_cost_text_and_changes_of_its_answer (timeout)"]
    assert ci_health.failing_tests((FIXTURES / "log-tail-139701557225.txt").read_text()) == [
        "tests/test_doc_citations.py::test_the_citations_resolve",
        "tests/test_gates_command.py::test_the_script_runs_every_gate_in_the_table",
        "tests/test_suppressions.py::test_the_held_ledger_is_what_the_code_is"]
    assert ci_health.failing_tests("all green") == []


def test_a_teardown_error_names_its_test():
    """pytest reports a teardown failure, the per-test time ceiling's among them, as ERROR, not FAILED."""
    log = "ERROR tests/test_x.py::test_slow - tests/test_x.py::test_slow took 4.20s of wall clock\n"
    assert ci_health.failing_tests(log) == ["tests/test_x.py::test_slow"]


def classified(stub: Stub | None = None) -> list[ci_health.Run]:
    return ci_health.split(ci_health.GitHub("o/r", stub or Stub()), runs())


def test_a_run_is_full_when_a_full_playthrough_job_ran_not_by_how_long_it_took():
    found = classified()
    assert [r.id for r in found if r.full] == [FULL]
    # the 129.6 min run is the only full one; the run that failed (153.8 min) and a slow default (70.1 min) are not judged by length
    assert {r.id: r.full for r in found if r.wall_min > 60} == {45734977711: False, 45653693675: False, FULL: True, 45589207555: False}
    assert not [r for r in classified(Stub(full=frozenset())) if r.full]
    assert [r.id for r in classified(Stub(full=frozenset({45746061784}))) if r.full] == [45746061784]


def test_a_full_job_on_a_later_page_is_found():
    stub = Stub()
    assert FULL in {r.id for r in classified(stub) if r.full}
    assert 2 in stub.pages


class FakeGh:
    """`subprocess.run` for `gh`: each call pops the next (returncode, stdout, stderr)."""

    def __init__(self, *replies: tuple[int, str, str]) -> None:
        self.replies, self.calls = list(replies), 0

    def __call__(self, cmd: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        self.calls += 1
        code, out, err = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        return subprocess.CompletedProcess(cmd, code, out, err)


BAD_GATEWAY = (1, "", "gh: Server Error (HTTP 502)")


def test_a_502_then_success_is_retried_and_logged(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    fake = FakeGh(BAD_GATEWAY, BAD_GATEWAY, (0, "ok", ""))
    monkeypatch.setattr(subprocess, "run", fake)
    assert ci_health.gh_cli(["api", "x", "y"]) == "ok" and fake.calls == 3
    assert capsys.readouterr().out.splitlines() == ["event=ci_health.retry status=502 attempt=1", "event=ci_health.retry status=502 attempt=2"]


def test_a_persistent_5xx_is_reported_and_exits_zero(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path):
    fake = FakeGh(BAD_GATEWAY)
    monkeypatch.setattr(subprocess, "run", fake)
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary.md"))
    assert ci_health.main(["--repo", "o/r", "--budget-min", "10", "--full-budget-min", "180"]) == 0
    out = capsys.readouterr().out
    assert fake.calls == ci_health.TRIES and out.count("event=ci_health.retry status=502") == ci_health.TRIES - 1
    assert "event=ci_health.unavailable" in out and "HTTP 502" in (tmp_path / "summary.md").read_text()


def test_a_network_error_is_transient_and_a_forge_refusal_still_fails(monkeypatch: pytest.MonkeyPatch):
    """Control: a 403 or a 404 is a real error (a missing permission, a wrong repo), not retried, and exits non-zero."""
    fake = FakeGh((1, "", "Get https://api.github.com: dial tcp: connection refused"))
    monkeypatch.setattr(subprocess, "run", fake)
    with pytest.raises(ci_health.Unavailable):
        ci_health.gh_cli(["api", "x", "y"])
    refused = FakeGh((1, "", "gh: Resource not accessible by integration (HTTP 403)"))
    monkeypatch.setattr(subprocess, "run", refused)
    with pytest.raises(SystemExit) as gone:
        ci_health.main(["--repo", "o/r", "--budget-min", "10", "--full-budget-min", "180"])
    assert refused.calls == 1 and not isinstance(gone.value, ci_health.Unavailable) and "403" in str(gone.value.code)


def test_each_kind_has_its_own_median_and_worst():
    found = classified()
    assert ci_health.median_worst([r for r in found if r.full]) == (pytest.approx(129.6, abs=0.1), pytest.approx(129.6, abs=0.1))
    default = ci_health.median_worst([r for r in found if not r.full])
    assert default is not None and (round(default[0], 1), round(default[1], 1)) == (21.6, 70.1)


def run_health(stub: Stub, budget: float, full_budget: float, tests: str = "^no test job$") -> None:
    ci_health.run(ci_health.GitHub("o/r", stub), budget, full_budget, 7, "CI", re.compile(tests), False, NOW)


def budget_issue(stub: Stub) -> str:
    bodies = [a[a.index("--body") + 1] for a in stub.issued if a[:2] == ["issue", "create"] and "ci-health-budget" in a]
    assert len(bodies) == 1
    return bodies[0]


def test_a_full_run_does_not_count_against_the_default_budget():
    stub = Stub()
    run_health(stub, budget=100, full_budget=200)
    assert stub.issued == []


def test_a_slow_default_run_is_over_the_default_budget_and_the_full_run_is_not_listed_in_it():
    stub = Stub()
    run_health(stub, budget=10, full_budget=200)
    body = budget_issue(stub)
    assert "default runs" in body and "median 21.6 min" in body and "full runs" not in body
    assert f"/{FULL}" not in body and "70 min" in body


def test_a_full_run_over_its_own_budget_is_reported_and_the_default_runs_are_left_out():
    stub = Stub()
    run_health(stub, budget=100, full_budget=100)
    body = budget_issue(stub)
    assert "full runs" in body and "median 129.6 min" in body and "130 min" in body and "default runs" not in body


def test_both_kinds_over_budget_make_one_issue_with_both_sections():
    stub = Stub()
    run_health(stub, budget=10, full_budget=100)
    assert [a[a.index("--label") + 1] for a in stub.issued if a[:2] == ["issue", "create"]] == ["ci-health-budget"]
    assert "default runs" in budget_issue(stub) and "full runs" in budget_issue(stub)


def test_a_rerun_opens_one_issue_and_over_the_budget_another(capsys: pytest.CaptureFixture[str]):
    stub = Stub()
    run_health(stub, 10, 200, TESTS.pattern)
    creates = [a for a in stub.issued if a[:2] == ["issue", "create"]]
    assert [a[a.index("--label") + 1] for a in creates] == ["ci-health-budget", "ci-health-reruns"]
    assert "tests (c)" in creates[1][creates[1].index("--body") + 1] and "median 21.6 min" in creates[0][creates[0].index("--body") + 1]
    assert "reruns_passed=1" in capsys.readouterr().out


def test_an_open_issue_is_updated_not_duplicated():
    stub = Stub(existing=41)
    run_health(stub, 10, 200, TESTS.pattern)
    assert [a[:3] for a in stub.issued if a[:2] == ["issue", "edit"]] == [["issue", "edit", "41"]] * 2
    assert not [a for a in stub.issued if a[:2] == ["issue", "create"]]


def test_within_budget_with_no_rerun_prints_one_line_and_opens_nothing(capsys: pytest.CaptureFixture[str]):
    stub = Stub()
    run_health(stub, 100, 200)
    assert stub.issued == []
    assert capsys.readouterr().out.strip() == (
        "event=ci_health days=7 default_runs=5 default_median_min=21.6 default_worst_min=70.1 default_budget_min=100 "
        "full_runs=1 full_median_min=129.6 full_worst_min=129.6 full_budget_min=200 reruns_passed=0 issues=none")


def test_a_clean_night_closes_each_open_issue(capsys: pytest.CaptureFixture[str]):
    stub = Stub(existing=41)
    run_health(stub, 100, 200)
    assert [a[:3] for a in stub.issued] == [["issue", "close", "41"]] * 2
    assert "issues=budget closed #41;reruns closed #41" in capsys.readouterr().out


def test_a_window_with_no_passing_run_closes_nothing():
    """No passing run means the median is unknown, not back under budget, and no run at all is no evidence of no rerun."""
    stub = Stub(existing=41)
    ci_health.run(ci_health.GitHub("o/r", stub), 100, 200, 7, "no such workflow", TESTS, False, NOW)
    assert stub.issued == []
