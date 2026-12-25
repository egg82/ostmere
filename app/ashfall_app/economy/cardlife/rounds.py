"""Finishes that the story made nothing of, and would make nothing of again: the loop goes on past them, so that a card done over and over
costs the story one look and not one a time."""
from collections.abc import Mapping
from dataclasses import dataclass, replace

from ...design.catalogue import Catalogue
from ...design.conditions import Name, Value
from ...design.ids import StateId
from ..bill.paying import unsettled
from ..settling.alike import Known
from ..state import Economy, Finished
from .repeats import Seen

GO_ON = 100
"""The most in one step, so that whoever may end the work between two steps is still asked."""


@dataclass(frozen=True)
class Over:
    """A finish and the bar that ended with it, for the next `run` if nothing came of it but its count and its time."""

    finished: Finished
    bar: Seen | None

    def again(self, catalogue: Catalogue, done: Finished) -> bool:
        return not catalogue.cards[done.card].outcomes and replace(done, stage=self.finished.stage, at=self.finished.at) == self.finished


@dataclass(frozen=True)
class Back:
    """How a loop stood at a finish that it went on from. What stops it before the next finish is for the run after this one."""

    economy: Economy
    finished: Finished
    earlier: tuple[Finished, ...]
    counts: Mapping[StateId, Value]
    stood: tuple[Name, ...]
    left: tuple[Name, ...]
    bar: Seen | None


def unnoticed(over: Over | None, begun: Known | None, stands: object, economy: Economy, catalogue: Catalogue, done: Finished) -> bool:
    """The same finish as the last, in a town that stands as it stood after that one, which the story has looked at."""
    return over is not None and begun is not None and begun.stands is stands and over.again(catalogue, done) and (
        begun.like(economy) and not unsettled(economy))
