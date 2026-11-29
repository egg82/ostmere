"""tools/nightly_verdict.py: a readout that differs never turns a run red and the nightly's refresh carries it, while a
failed nightly still holds `release`. The cases build verdicts the way the readout jobs do (`write_verdict`) and decide with
the functions the workflow calls."""
from pathlib import Path
from typing import Any

import yaml

from tools import nightly_verdict as nv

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
        assert job["steps"][uses[0]]["if"] == "always()", name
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
