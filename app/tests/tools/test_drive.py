"""A short play of the playtest driver replays to the same save, and a changed line is named."""
import json
from collections import Counter
from pathlib import Path

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.game import actions as a
from ashfall_app.game import api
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


def test_an_offer_that_the_game_refuses_is_told(made: Catalogue, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_: object) -> a.Refusal:
        return a.Refusal(a.Why.BUSY)

    monkeypatch.setattr(api, "act", refuse)
    tally = Counter[str]()
    play(made, Policy(stay_s=1), tmp_path, Limits(visits=1), tally=tally)
    assert tally["refused-offer"]
    noted = [x for line in (tmp_path / "log.jsonl").read_text().splitlines() if (x := json.loads(line))["do"] == "wrong"]
    assert noted[0]["kind"] == "refused-offer" and (tmp_path / noted[0]["save"]).exists()
