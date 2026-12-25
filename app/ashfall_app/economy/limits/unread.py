"""The levels that nothing but the story reads. Once the story is done with one, whether it holds makes no difference to anybody until time
stops, and then every count is worked out afresh."""
from collections.abc import Iterable, Iterator
from dataclasses import fields, is_dataclass
from typing import Any

from ...design.catalogue import Catalogue
from ...design.compile.source import is_record
from ...design.ids import StateId

STORYS = ("digest", "stretches", "states", "beats", "questions", "lines", "line_ids", "stores", "sums", "screens", "edge", "maps")
"""The parts of a catalogue that the economy doesn't move by. What one state names of another is looked at by itself."""


def for_the_story(made: Catalogue) -> frozenset[StateId]:
    """One whose end is not where it is set stays out: the save remembers whether it holds."""
    named = {name for part in fields(made) if part.name not in STORYS for name in _names(getattr(made, part.name))}
    for state in made.states.values():
        named |= {name for part in fields(state) if part.name != "id" for name in _names(getattr(state, part.name))}
    return frozenset(state for state, level in made.levels.items() if level.ends is None and str(state) not in named)


def _names(value: Any) -> Iterator[str]:
    held: Iterable[Any] = ()
    if isinstance(value, str):
        yield value
    elif is_dataclass(value):
        held = (getattr(value, part.name) for part in fields(value))
    elif is_record(value):
        held = (*value.keys(), *value.values())
    elif type(value) in (tuple, frozenset):
        held = value
    for inner in held:
        yield from _names(inner)
