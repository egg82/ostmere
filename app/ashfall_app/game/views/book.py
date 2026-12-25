"""The Book of a view: its parts, their pages and what was decided on them."""
from dataclasses import dataclass
from enum import Enum

from ...design.ids import PersonId
from ...design.parts.marks import PageMark
from ...engine.core.ids import OfferId
from ..told import Spoken


class BookPart(Enum):
    HAPPENED = "happened"
    JOURNAL = "journal"
    DONE = "done"
    PEOPLE = "people"
    NOTES = "notes"
    WAITING = "waiting"
    """Its rows are the view's questions, so it has no pages of its own."""
    LONG_WORK = "long_work"


@dataclass(frozen=True)
class Decided:
    """A question that has an answer."""

    question: OfferId
    row_line: str
    """What its closed row says (SC20)."""
    asked: tuple[str, ...]
    """What its card says now besides its buttons, or `told` where it says nothing else."""
    answer: str
    """The button of the answer that stands."""
    change: bool
    """It can be changed for now (SC20)."""


@dataclass(frozen=True)
class PageView:
    page: str
    title: str
    new: bool
    lines: tuple[Spoken, ...]
    person: PersonId | None
    sketch: str | None
    """A piece id. None: the page has none and is finished without it (SC73)."""
    gone: tuple[str, ...]
    """Sentences saying what has gone from the page (SC52)."""
    decided: tuple[Decided, ...] = ()
    """What the person asked."""
    days: tuple[str, ...] = ()
    """The pages of the days they spoke, oldest first."""
    day_number: int | None = None
    """The number of a chronicle day's page, as its heading says it."""
    stains: tuple[PageMark, ...] = ()
    """The stains on a journal page (design 84)."""


@dataclass(frozen=True)
class PartView:
    """One part of the Book that has opened, its pages oldest first."""

    part: BookPart
    title: str
    pages: tuple[PageView, ...]
