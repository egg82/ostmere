"""What the save keeps for the page alone, so that a reload shows it again: what the player has opened, read or dismissed, and what
the last visit told. No rule reads it, and changing it isn't an action: it doesn't move Save.actions (EN78). A scene that was
picked and not yet read to its end is in Story.unshown."""
from collections.abc import Mapping
from dataclasses import dataclass, field, replace

from ..design.ids import PersonId, PlaceId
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
    read: frozenset[str] = frozenset()
    """Pages of the Book. A page's id changes when it gets a line, so a page that changes is new again (SC51, SC52)."""
    cards: Mapping[CardId, CardLook] = field(default_factory=dict[CardId, CardLook])
    """A card that isn't here has never been looked at."""
    people: frozenset[PersonId] = frozenset()
    """Whom the town's picture has drawn while it was on screen, and whoever spoke in a coming home, a job's end or a reply that was
    shown. They are met by that, for good."""


@dataclass(frozen=True)
class Page:
    looked: Look = field(default_factory=Look)
    notes: tuple[Note, ...] = ()
    """Oldest first."""
    last: LastVisit = field(default_factory=LastVisit)
    unheard: frozenset[LineKey] = frozenset()
    """The lines of `last` that the page hasn't said it has shown: the coming home's, and those of `talk` that answered an action. A new
    visit doesn't put them away."""


def looked(page: Page, look: Look, dismissed: frozenset[LineKey] = frozenset(), shown: frozenset[LineKey] = frozenset()) -> Page:
    """Only ever adds, so the same twice is the same as once and two devices can't undo each other's."""
    was = page.looked
    now = Look(was.screens | look.screens, was.places | look.places, was.sheets | look.sheets, was.stores | look.stores,
               was.questions | look.questions, was.read | look.read, {**was.cards, **look.cards}, was.people | look.people)
    return replace(page, looked=now, unheard=page.unheard - shown, notes=tuple(
        replace(n, dismissed=True) if n.said.line in dismissed else n for n in page.notes))


def _unheard(page: Page, said: tuple[Said, ...]) -> tuple[Said, ...]:
    return tuple(s for s in said if s.line in page.unheard)


def told(page: Page, began: bool, more: LastVisit, notes: tuple[Said, ...] = ()) -> Page:
    """After a visit has spoken. One that `began` puts the last one's words away, but for a coming home or a reply that was never shown;
    else a finished card has added to them. A new coming home takes the old one's place."""
    was = LastVisit(_unheard(page, page.last.coming_home), talk=_unheard(page, page.last.talk)) if began else page.last
    unheard = page.unheard
    if more.coming_home:
        unheard = unheard - {s.line for s in was.coming_home} | {s.line for s in more.coming_home}
    last = LastVisit(more.coming_home or was.coming_home, was.ended + more.ended, was.talk + more.talk)
    return replace(page, last=last, unheard=unheard, notes=page.notes + tuple(Note(n) for n in notes))


def replied(page: Page, lines: tuple[Said, ...]) -> Page:
    """After an action has been answered with `lines`. They stay until the page says it has shown them, since its answer can be lost."""
    return replace(page, last=replace(page.last, talk=page.last.talk + lines), unheard=page.unheard | {s.line for s in lines})
