"""tools/nightly_verdict.py: a failed nightly holds `release`, unless it failed only on a time limit."""
import json
import shutil
from pathlib import Path
from typing import Any

from tools import nightly_verdict as nv

GATE = Path(__file__).resolve().parent / "nightly_gate"


def test_release_holds_only_for_a_failed_nightly():
    assert nv.held("failure")
    assert not nv.held("success")
    assert not nv.held("")


def test_release_check_exit_codes():
    assert nv.main(["held", "--conclusion", "success"]) == 0
    assert nv.main(["held", "--conclusion", "failure"]) == 1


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
