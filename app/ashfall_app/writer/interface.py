"""The writer's client: what answers a job. NullClient is the default, so the game runs with no API key: it returns the
authored stand-in. The live client (live.py) implements the same Protocol."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol

from .kinds import Attrs, JobKind, Lens


@dataclass(frozen=True)
class Job:
    """One line wanted for one save. `facts` are the kind's caller facts, each as attributes (kinds.Attrs). `draw` is
    the save's count of earlier jobs of this kind, from its stored history: it is k for every bag the job draws from,
    so the same save, kind and draw always give the same lens and pool items."""

    save_id: str
    kind: str
    stand_in: str
    facts: Mapping[str, Attrs]
    draw: int


@dataclass(frozen=True)
class Brief:
    """What one call is asked, every choice already made by code (brief.assemble): the lens, and the facts in order,
    the caller's first, then one drawn from each pool."""

    kind: JobKind
    lens: Lens
    facts: tuple[tuple[str, Attrs], ...]


class Client(Protocol):
    def write(self, brief: Brief, stand_in: str) -> str:
        """The text for one job. `stand_in` is the authored line the game plays when nothing better exists; it is
        never part of the prompt (a quoted line becomes the shape of the reply). Raises on any failure; the Writer
        answers with the stand-in then."""
        ...


class NullClient:
    def write(self, brief: Brief, stand_in: str) -> str:
        return stand_in
