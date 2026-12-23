"""What the save keeps for the page alone, so that a reload shows it again: what the player has opened, read or dismissed, and what
the last visit told. No rule reads it, and changing it isn't an action: it doesn't move Save.actions (EN78). A scene that was
picked and not yet read to its end is in Story.unshown."""
from collections.abc import Mapping
from dataclasses import dataclass, field, replace

from ..design.ids import PlaceId
from ..economy.state import Hurt
from ..engine.core.ids import CardId, LineKey, OfferId, StoreId
from ..story.state import Result, Said


@dataclass(frozen=True)
class Ended:
    """A job that ended, told once (SC31)."""

    result: Result
    hurts: tuple[Hurt, ...]
    """Who was hurt as it ended, and until when."""


@dataclass(frozen=True)
class LastVisit:
    """What the last visit said, but for its scenes."""

    coming_home: tuple[Said, ...] = ()
    ended: tuple[Ended, ...] = ()
    talk: tuple[Said, ...] = ()


@dataclass(frozen=True)
class CardLook:
    """A card as the player last saw it, to say what has changed since (SC22)."""

    stage: int
    price: Mapping[StoreId, int]
    """What the stage takes, in engine units."""
    could_start: bool


@dataclass(frozen=True)
class Note:
    """A note keeps its words after it is dismissed, for the Book (SC53)."""

    said: Said
    dismissed: bool = False


@dataclass(frozen=True)
class Look:
    """What the player has opened, read or dismissed since the page last said. Ids of different kinds can be the same word, so each kind
    has its own."""

    screens: frozenset[str] = frozenset()
    """ScreenKind values."""
    places: frozenset[PlaceId] = frozenset()
    sheets: frozenset[str] = frozenset()
    """Of the map."""
    stores: frozenset[StoreId] = frozenset()
    questions: frozenset[OfferId] = frozenset()
    read: frozenset[LineKey] = frozenset()
    """Lines of the Book. A page with a line that isn't here is new, so a page that changes is new again (SC51, SC52)."""
    cards: Mapping[CardId, CardLook] = field(default_factory=dict[CardId, CardLook])
    """A card that isn't here has never been looked at."""


@dataclass(frozen=True)
class Page:
    looked: Look = field(default_factory=Look)
    notes: tuple[Note, ...] = ()
    """Oldest first."""
    last: LastVisit = field(default_factory=LastVisit)


def looked(page: Page, look: Look, dismissed: frozenset[LineKey] = frozenset()) -> Page:
    """Only ever adds, so the same twice is the same as once and two devices can't undo each other's."""
    was = page.looked
    now = Look(was.screens | look.screens, was.places | look.places, was.sheets | look.sheets, was.stores | look.stores,
               was.questions | look.questions, was.read | look.read, {**was.cards, **look.cards})
    return replace(page, looked=now, notes=tuple(
        replace(n, dismissed=True) if n.said.line in dismissed else n for n in page.notes))


def told(page: Page, began: bool, more: LastVisit, notes: tuple[Said, ...] = ()) -> Page:
    """After a visit has spoken. One that `began` puts the last one's words away; else a finished card has added to them."""
    was = LastVisit() if began else page.last
    last = LastVisit(was.coming_home + more.coming_home, was.ended + more.ended, was.talk + more.talk)
    return replace(page, last=last, notes=page.notes + tuple(Note(n) for n in notes))
