"""Only main publishes: a push to reset runs CI, and no job or step that releases runs outside main."""
from pathlib import Path
from typing import Any

import yaml

CI = Path(__file__).resolve().parents[3] / ".github" / "workflows" / "ci.yml"
MAIN_ONLY = {"release", "scene-art-drift"}
ON_MAIN = "github.ref == 'refs/heads/main'"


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
    assert ON_MAIN in yaml.safe_load(CI.with_name("nightly.yml").read_text())["jobs"]["refresh-readouts"]["if"]
