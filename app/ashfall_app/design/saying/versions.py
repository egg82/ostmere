"""Which version of a line plays (EN71)."""
from collections.abc import Callable
from itertools import groupby
from typing import Protocol

from ..catalogue import Catalogue
from ..conditions import Condition, Facts
from ..facts import KeptFacts
from ..records import Line, Slot
from ..until_change.same import Same


class Holds(Protocol):
    def holds(self, when: Condition) -> bool: ...


def speaks(line: Line, facts: Holds) -> bool:
    """Its `when` holds, and nothing hushes it (EN12)."""
    return facts.holds(line.hush) and facts.holds(line.when)


def _any(line: Line) -> bool:
    return True


_HELD = Same[dict[Slot | str, tuple[Line, ...]]]()


def versions(catalogue: Catalogue, where: Slot | str, facts: Facts, fits: Callable[[Line], bool] = _any) -> tuple[Line, ...]:
    """For each `seq`, the first version that holds, of those that `fits` lets in."""
    if fits is _any and isinstance(facts, KeptFacts):
        known = _HELD.of(facts.stands, dict[Slot | str, tuple[Line, ...]])
        if where not in known:
            known[where] = _versions(catalogue, where, facts, fits)
        return known[where]
    return _versions(catalogue, where, facts, fits)


def _versions(catalogue: Catalogue, where: Slot | str, facts: Facts, fits: Callable[[Line], bool]) -> tuple[Line, ...]:
    by_seq = groupby(filter(fits, catalogue.lines.get(where, ())), key=lambda line: line.seq)
    held = (next((line for line in group if speaks(line, facts)), None) for _, group in by_seq)
    return tuple(line for line in held if line is not None)
