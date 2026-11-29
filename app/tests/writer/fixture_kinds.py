"""The writer tests' kinds (kinds.json beside this file: neutral placeholder text, no content) and a job of each."""
from pathlib import Path

from ashfall_app.writer.interface import Job
from ashfall_app.writer.kinds import Attrs, load_kinds
from ashfall_app.writer.queue import Queue

ARRIVAL, QUEST = load_kinds(Path(__file__).parent / "kinds.json")
WHO = {"count": "2", "trade": "smith"}


def facts(kind: str = ARRIVAL.name) -> dict[str, Attrs]:
    return {"who": WHO} if kind == ARRIVAL.name else {}


def job(save: str = "a", draw: int = 0, stand_in: str = "stand-in", kind: str = ARRIVAL.name) -> Job:
    return Job(save, kind, stand_in, facts(kind), draw)


def ask(q: Queue, save: str = "a", stand_in: str = "stand-in", kind: str = ARRIVAL.name) -> Job | None:
    """A job of the fixture's facts asked of `q`."""
    return q.ask(save, kind, stand_in, facts(kind))
