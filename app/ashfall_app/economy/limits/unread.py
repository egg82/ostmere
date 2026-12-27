"""The levels that nothing but the story reads. Once the story is done with one, whether it holds makes no difference to anybody until time
stops, and then every count is worked out afresh."""
from collections.abc import Iterable
from dataclasses import fields, is_dataclass
from functools import cache
from typing import Any

from ...design.catalogue import Catalogue
from ...design.compile.source import is_record
from ...design.ids import StateId

STORYS = ("digest", "stretches", "states", "beats", "questions", "lines", "line_ids", "stores", "sums", "screens", "edge", "maps")
"""The parts of a catalogue that the economy doesn't move by. What one state names of another is looked at by itself."""


def for_the_story(made: Catalogue) -> frozenset[StateId]:
    """One whose end is not where it is set stays out: the save remembers whether it holds."""
    parts = [getattr(made, name) for name in _parts(type(made)) if name not in STORYS]
    parts += (getattr(state, name) for state in made.states.values() for name in _parts(type(state)) if name != "id")
    named = _names(parts)
    return frozenset(state for state, level in made.levels.items() if level.ends is None and str(state) not in named)


@cache
def _parts(kind: type[Any]) -> tuple[str, ...]:
    return tuple(part.name for part in fields(kind))


def _names(values: Iterable[Any]) -> set[str]:
    """Every string anywhere in these."""
    found, todo = set[str](), list(values)
    while todo:
        value: Any = todo.pop()
        if isinstance(value, str):
            found.add(value)
        elif is_dataclass(value):
            todo += [getattr(value, name) for name in _parts(type(value))]
        elif is_record(value):
            todo += value.keys()
            todo += value.values()
        elif type(value) in (tuple, frozenset):
            todo += value
    return found
