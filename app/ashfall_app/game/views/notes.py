"""A note (SC53): up beside its thing, and after that on its page of the Book."""
from dataclasses import dataclass

from ...engine.core.ids import LineKey
from ..told import Beside, Link, Spoken


@dataclass(frozen=True)
class NoteView:
    """A note that nobody has dismissed (SC53)."""

    line: LineKey
    text: str
    beside: Beside | None
    links: tuple[Link, ...]
    leads: Beside | None = None   # where a tap on it goes (SC2); None: nowhere


@dataclass(frozen=True)
class NoteSpoken(Spoken):
    """A note as its page of the Book has it."""

    leads: Beside | None = None   # where a tap on it goes (SC2); None: nowhere
