"""tools/nightly_verdict.py: a readout that differs never turns a run red and the nightly's refresh carries it, while a
failed nightly still holds `release`. The cases build verdicts the way the readout jobs do (`write_verdict`) and decide with
the functions the workflow calls."""
import json
import shutil
from pathlib import Path
from typing import Any

import yaml

from tools import nightly_verdict as nv

GATE = Path(__file__).resolve().parent / "nightly_gate"
WORKFLOWS = Path(__file__).resolve().parent.parents[2] / ".github" / "workflows"


def leg(tmp: Path, job: str, index: int, total: int, status: str, changed: tuple[str, ...]) -> None:
    readouts = tmp / f"new-{job}-{index}"
    readouts.mkdir()
    for name in changed:
        (readouts / name).write_text("x\n")
    nv.write_verdict(job, index, total, status, readouts, tmp / "verdicts")


def test_any_changed_readout_in_any_leg_is_drift(tmp_path: Path):
    leg(tmp_path, "playthrough", 0, 2, "success", ())
    leg(tmp_path, "playthrough", 1, 2, "success", ("dayone-typical.txt",))
    assert nv.drifted(nv.load_verdicts(tmp_path / "verdicts"))


def test_no_changed_readout_and_no_verdict_are_not_drift(tmp_path: Path):
    assert not nv.drifted(nv.load_verdicts(tmp_path / "verdicts"))
    leg(tmp_path, "playthrough", 0, 1, "success", ())
    assert not nv.drifted(nv.load_verdicts(tmp_path / "verdicts"))


def test_the_nightly_refreshes_only_when_readouts_drifted_and_nothing_else_is_red():
    assert nv.refresh("true", "success", "success")
    assert not nv.refresh("true", "failure", "success")
    assert not nv.refresh("true", "success", "failure")
    assert not nv.refresh("false", "success", "success")
    assert not nv.refresh("", "success", "success")


def test_release_holds_only_for_a_failed_nightly():
    assert nv.held("failure")
    assert not nv.held("success")
    assert not nv.held("")


def test_release_check_exit_codes():
    assert nv.main(["held", "--conclusion", "success"]) == 0
    assert nv.main(["held", "--conclusion", "failure"]) == 1


def test_drift_end_to_end_through_the_cli(tmp_path: Path, capsys: Any):
    readouts = tmp_path / "readouts-new"
    readouts.mkdir()
    nv.main(["verdict", "--job", "tests", "--status", "success", "--readouts", str(readouts), "--out", str(tmp_path / "v")])
    nv.main(["drift", "--verdicts", str(tmp_path / "v")])
    assert capsys.readouterr().out == "drift=false\n"
    (readouts / "dayone-typical.txt").write_text("x\n")
    nv.main(["verdict", "--job", "playthrough", "--status", "success", "--readouts", str(readouts), "--out", str(tmp_path / "v")])
    nv.main(["drift", "--verdicts", str(tmp_path / "v")])
    assert capsys.readouterr().out == "drift=true\n"
    nv.main(["decide", "--drift", "true", "--deep", "success", "--health", "success"])
    assert capsys.readouterr().out == "refresh=true\n"


def test_body_lists_ids_only():
    text = nv.body(["app/tests/readouts/dayone-typical.txt", "app/tests/readouts/opening.txt"])
    assert "- `dayone-typical`\n- `opening`\n" in text and "app/tests" not in text


def test_the_refresh_names_the_cost_table_when_it_changed_and_only_then():
    readouts, costs = "app/tests/readouts/opening.txt", nv.COSTS
    assert nv.title([readouts], "7") == "Refresh readouts from nightly 7"
    assert nv.title([costs], "7") == "Refresh chapter-save costs from nightly 7"
    assert nv.title([readouts, costs], "7") == "Refresh readouts and chapter-save costs from nightly 7"
    assert "cost table" in nv.body([costs]) and "Readouts" not in nv.body([costs])
    assert "cost table" not in nv.body([readouts]) and "- `opening`" in nv.body([readouts, costs])


def test_every_job_that_fails_on_drift_records_its_verdict_first():
    jobs: dict[str, Any] = yaml.safe_load((WORKFLOWS / "ci.yml").read_text())["jobs"]
    drifting = {name: job for name, job in jobs.items() if any(s.get("uses") == "./.github/actions/readout-differs" for s in job["steps"])}
    assert len(drifting) >= 7
    for name, job in drifting.items():
        uses = [i for i, s in enumerate(job["steps"]) if s.get("uses") == "./.github/actions/readout-verdict"]
        lists = [i for i, s in enumerate(job["steps"]) if s.get("uses") == "./.github/actions/readout-differs"]
        assert uses and uses[0] < lists[0], name
        # a week-two group's idle leg skips every step (tools/full_run/groups.py)
        assert job["steps"][uses[0]]["if"] in ("always()", "always() && matrix.shard != 'idle'"), name
    assert "refresh-readouts" in yaml.safe_load((WORKFLOWS / "nightly.yml").read_text())["jobs"]


def run_report(tmp: Path, changed: tuple[str, ...]) -> str:
    tmp.mkdir()
    readouts = tmp / "readouts-new"
    readouts.mkdir()
    for name in changed:
        (readouts / name).write_text("x\n")
    summary = tmp / "summary.md"
    nv.report("42", readouts, summary)
    return summary.read_text() if summary.exists() else ""


def test_a_differing_readout_is_listed_and_fails_no_job(tmp_path: Path):
    summary = run_report(tmp_path / "differs", ("dayone-typical.txt",))
    assert "`dayone-typical.txt`" in summary and "readouts_pull 42" in summary
    assert nv.main(["report", "--run", "42", "--readouts", str(tmp_path / "differs" / "readouts-new")]) == 0


def test_nothing_differing_reports_nothing(tmp_path: Path):
    assert run_report(tmp_path / "same", ()) == ""


def test_the_nightly_decides_on_the_runs_drift_and_only_a_green_run():
    steps = yaml.safe_load((WORKFLOWS / "nightly.yml").read_text())["jobs"]["refresh-readouts"]["steps"]
    decide = next(s for s in steps if s.get("id") == "decide")
    assert decide["if"] == "needs.full.result == 'success'"
    assert "needs.full.outputs.drift" in decide["run"]


def test_a_test_failure_still_fails_a_pull_request_job():
    jobs: dict[str, Any] = yaml.safe_load((WORKFLOWS / "ci.yml").read_text())["jobs"]
    for name, job in jobs.items():
        steps = job["steps"]
        if not any(s.get("uses") == "./.github/actions/readout-differs" for s in steps):
            continue
        tests = [s for s in steps if "pytest" in str(s.get("run", ""))]
        assert tests and all("continue-on-error" not in s and "|| true" not in s["run"] for s in tests), name


def save_job(tmp: Path, job_id: int, name: str, conclusion: str, log: str | None = None, annotations: str | None = None) -> None:
    """One job the way the workflow saves it; a None log or annotations is a fetch that failed (no file)."""
    (tmp / f"{job_id}.json").write_text(json.dumps({"name": name, "conclusion": conclusion}))
    if log is not None:
        (tmp / f"{job_id}.log").write_text(log)
    if annotations is not None:
        (tmp / f"{job_id}.annotations.json").write_text(annotations)


TIME_LOG = (GATE / "time_only.log").read_text()
REAL_LOG = (GATE / "assertion.log").read_text()
WALL_LOG = (GATE / "wall_clock.log").read_text()
THREAD_LOG = (GATE / "thread_timeout.log").read_text()
LIMIT = (GATE / "limit.annotations.json").read_text()


def gate(tmp: Path) -> bool:
    return nv.held("failure", nv.classify_jobs(tmp))


def test_a_job_that_failed_only_on_pytest_timeouts_does_not_hold(tmp_path: Path):
    save_job(tmp_path, 1, "full / playthrough-week-two (fortyfour)", "failure", TIME_LOG)
    assert nv.classify_jobs(tmp_path) == {"full / playthrough-week-two (fortyfour) (1)": "time"}
    assert not gate(tmp_path)


def test_the_per_test_wall_clock_ceiling_is_a_time_limit(tmp_path: Path):
    save_job(tmp_path, 1, "full / tests (a)", "failure", WALL_LOG)
    assert nv.classify_jobs(tmp_path) == {"full / tests (a) (1)": "time"}
    assert not gate(tmp_path)


def test_a_pytest_timeout_that_ends_the_process_with_no_summary_is_a_time_limit(tmp_path: Path):
    """The thread method prints its banner and a stack dump and exits the run: no `FAILED` line, no summary."""
    save_job(tmp_path, 1, "full / tests (b)", "failure", THREAD_LOG)
    assert nv.classify_jobs(tmp_path) == {"full / tests (b) (1)": "time"}
    assert not gate(tmp_path)


def test_a_thread_timeout_banner_beside_an_assertion_holds(tmp_path: Path):
    save_job(tmp_path, 1, "full / tests (b)", "failure", REAL_LOG + THREAD_LOG)
    assert gate(tmp_path)


def test_a_banner_the_run_survived_is_not_a_time_limit(tmp_path: Path):
    """No exit after the banner (the process went on, and something else failed it): nothing says time."""
    banner = [l for l in THREAD_LOG.splitlines(keepends=True) if "+ Timeout +" in l][0]
    save_job(tmp_path, 1, "full / tests (b)", "failure", banner + "2026-12-02T02:22:00.0000000Z ##[group]Post job cleanup\n")
    assert gate(tmp_path)


def test_a_wall_clock_failure_beside_an_assertion_in_one_job_holds(tmp_path: Path):
    save_job(tmp_path, 1, "full / tests (a)", "failure", WALL_LOG + REAL_LOG)
    assert gate(tmp_path)


def test_a_failed_assertion_holds(tmp_path: Path):
    save_job(tmp_path, 1, "full / playthrough-week-one", "failure", REAL_LOG)
    assert gate(tmp_path)


def test_one_real_job_holds_among_time_only_ones(tmp_path: Path):
    save_job(tmp_path, 1, "full / a", "failure", TIME_LOG)
    save_job(tmp_path, 2, "full / b", "failure", REAL_LOG)
    assert gate(tmp_path)


def test_a_timeout_beside_an_assertion_in_one_job_holds(tmp_path: Path):
    save_job(tmp_path, 1, "full / a", "failure", TIME_LOG + REAL_LOG)
    assert gate(tmp_path)


def test_a_cancelled_job_with_the_execution_limit_annotation_is_time_only(tmp_path: Path):
    save_job(tmp_path, 1, "full / chapter-saves-unread", "cancelled", None, LIMIT)
    assert nv.classify_jobs(tmp_path) == {"full / chapter-saves-unread (1)": "time"}
    assert not gate(tmp_path)


def test_a_cancelled_job_without_the_limit_annotation_holds(tmp_path: Path):
    save_job(tmp_path, 1, "full / x", "cancelled", None, "[]")
    assert gate(tmp_path)
    save_job(tmp_path, 2, "full / y", "cancelled")
    assert gate(tmp_path)


def test_a_failed_job_with_no_pytest_summary_holds(tmp_path: Path):
    save_job(tmp_path, 1, "full / ci-health", "failure", "2026-11-30T15:00:00.0000000Z ##[error]Process completed with exit code 1.\n")
    assert gate(tmp_path)


def test_an_unreadable_or_empty_log_holds(tmp_path: Path):
    save_job(tmp_path, 1, "full / a", "failure", "")
    assert gate(tmp_path)
    save_job(tmp_path, 2, "full / b", "failure", None)
    assert gate(tmp_path)


def test_ci_ok_is_skipped_and_does_not_decide(tmp_path: Path):
    save_job(tmp_path, 1, "full / playthrough-week-two (fortyfour)", "failure", TIME_LOG)
    save_job(tmp_path, 2, "full / ci-ok", "failure", "##[error]Process completed with exit code 1.\n")
    save_job(tmp_path, 3, "ci-ok", "failure", "")
    assert sorted(nv.classify_jobs(tmp_path).values()) == ["skipped", "skipped", "time"]
    assert not gate(tmp_path)


def test_a_failed_run_with_no_failed_job_holds(tmp_path: Path):
    assert gate(tmp_path)
    assert nv.held("failure", None)
    save_job(tmp_path, 1, "ci-ok", "failure", "")
    assert gate(tmp_path)


def test_a_cancelled_run_is_read_like_a_failed_one(tmp_path: Path):
    save_job(tmp_path, 1, "full / turn-figures-eight", "cancelled", None, LIMIT)
    assert not nv.held("cancelled", nv.classify_jobs(tmp_path))
    save_job(tmp_path, 2, "full / playthrough-week-one", "failure", REAL_LOG)
    assert nv.held("cancelled", nv.classify_jobs(tmp_path))
    assert nv.held("cancelled", None)


def test_a_run_that_did_not_fail_never_holds(tmp_path: Path):
    assert not nv.held("success", {"x (1)": "real"})


def test_the_held_command_prints_a_line_per_job_and_the_verdict(tmp_path: Path, capsys: Any):
    jobs = tmp_path / "jobs"
    jobs.mkdir()
    save_job(jobs, 1, "full / a", "failure", TIME_LOG)
    save_job(jobs, 2, "full / ci-ok", "failure", "")
    assert nv.main(["held", "--conclusion", "failure", "--jobs", str(jobs)]) == 0
    assert capsys.readouterr().out.splitlines() == ["release.gate job=full / a (1) class=time", "release.gate job=full / ci-ok (2) class=skipped", "release.gate held=false"]
    shutil.copy(GATE / "assertion.log", jobs / "1.log")
    assert nv.main(["held", "--conclusion", "failure", "--jobs", str(jobs)]) == 1
    assert "release.gate held=true" in capsys.readouterr().out


def test_the_held_command_classifies_a_cancelled_run(tmp_path: Path, capsys: Any):
    save_job(tmp_path, 1, "full / turn-figures-eight", "cancelled", None, LIMIT)
    save_job(tmp_path, 2, "full / a", "failure", TIME_LOG)
    assert nv.main(["held", "--conclusion", "cancelled", "--jobs", str(tmp_path)]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "release.gate held=false"
