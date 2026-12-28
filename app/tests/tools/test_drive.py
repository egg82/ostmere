"""A short play of the playtest driver replays to the same save, and a changed line is named."""
import json
from pathlib import Path

from ashfall_app.design.catalogue import Catalogue
from tests.story.conftest import made
from tools.drive.policy import Policy
from tools.drive.run import Limits, play, replay

__all__ = ["made"]


def test_a_play_replays_and_a_changed_line_is_caught(made: Catalogue, tmp_path: Path) -> None:
    assert play(made, Policy(stay_s=1), tmp_path, Limits(visits=1)) == "visit limit"
    assert replay(made, tmp_path) is None
    log = tmp_path / "log.jsonl"
    lines = log.read_text().splitlines()
    at, line = next((i, line) for i, x in enumerate(lines) if (line := json.loads(x))["do"] == "act")
    lines[at] = json.dumps({**line, "t": line["t"] + 60})
    log.write_text("\n".join(lines))
    found = replay(made, tmp_path)
    assert found is not None and found.startswith(f"line {at + 1}: ") and line["hash"] in found
