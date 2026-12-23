"""Every `tools.` module, script path, test path and local action a workflow calls is a tracked file, so deleting one and
leaving its job behind is red here and not on the first run that reaches the job."""
import re
import subprocess
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[3]
# What a job writes itself and then reads.
MADE = {"app/ashfall_app/build", "app/ashfall_app/build/changes.txt"}
MODULE = re.compile(r"(?<![\w./-])(?:tools|ashfall_app)(?:\.[A-Za-z_]\w*)+")
PATH = re.compile(r"(?<![\w$/{}.-])(?:\./)?(?:app|tools|tests|generated|\.github)/[\w./*-]*")


def strings(value: Any) -> list[str]:
    if isinstance(value, dict):
        return [s for v in value.values() for s in strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in strings(v)]
    return [value] if isinstance(value, str) else []


def calls(workflow: dict[str, Any]) -> list[tuple[str, str, str]]:
    """(job, the working directory, what it names): `tools.x` modules and paths, from each job's `uses` and steps."""
    found: list[tuple[str, str, str]] = []
    for name, job in workflow["jobs"].items():
        default = job.get("defaults", {}).get("run", {}).get("working-directory", ".")
        for step in [{"uses": job.get("uses", "")}, *job.get("steps", [])]:
            cwd = step.get("working-directory", default if "run" in step else ".")
            for text in strings([step.get("run"), step.get("with"), step.get("uses")]):
                found += [(name, cwd, what) for what in MODULE.findall(text) + PATH.findall(text)]
    return found


def exists(cwd: str, what: str, tracked: set[str]) -> bool:
    here = "" if cwd == "." else cwd + "/"
    if MODULE.fullmatch(what):
        stem = here + what.replace(".", "/")
        return f"{stem}.py" in tracked or f"{stem}/__main__.py" in tracked
    path = here + what.removeprefix("./").rstrip("./")
    if path in MADE:
        return True
    if "*" in path:
        return any(fnmatchcase(t, path) for t in tracked)
    return path in tracked or any(t.startswith(path + "/") for t in tracked)


def missing(workflow: dict[str, Any], tracked: set[str]) -> list[str]:
    return [f"{job}: {what}" for job, cwd, what in calls(workflow) if not exists(cwd, what, tracked)]


def tracked_files() -> set[str]:
    return set(subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines())


def test_everything_the_workflows_call_exists():
    tracked, seen = tracked_files(), 0
    for path in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        workflow = yaml.safe_load(path.read_text())
        seen += len(calls(workflow))
        assert missing(workflow, tracked) == [], path.name
    assert seen > 20   # a pattern that stopped matching would pass over nothing


def test_a_planted_missing_call_is_named():
    planted = {"jobs": {"gone": {"steps": [
        {"working-directory": "app", "run": "python -m tools.no_such_tool\npython -m pytest tests/no_such_dir"},
        {"run": "python3 app/tools/no_such.py"},
        {"uses": "./.github/actions/no-such-action"},
    ]}}}
    assert missing(planted, tracked_files()) == [
        "gone: tools.no_such_tool", "gone: tests/no_such_dir", "gone: app/tools/no_such.py",
        "gone: ./.github/actions/no-such-action"]
