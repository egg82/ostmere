"""The writer tests' kinds (kinds.json beside this file: neutral placeholder text, no content) and a job of each."""
from pathlib import Path

from ashfall_app.writer.interface import Job
from ashfall_app.writer.kinds import load_kinds

ARRIVAL, QUEST = load_kinds(Path(__file__).parent / "kinds.json")
WHO = {"count": "2", "trade": "smith"}


def job(save: str = "a", draw: int = 0, stand_in: str = "stand-in", kind: str = ARRIVAL.name) -> Job:
    return Job(save, kind, stand_in, {"who": WHO} if kind == ARRIVAL.name else {}, draw)
