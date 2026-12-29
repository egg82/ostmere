"""What the save keeps for the page alone, so that a reload shows it again: what the player has opened, read or dismissed, and what
the last visit told. No rule reads it, and changing it isn't an action: it doesn't move Save.actions (EN78). A scene that was
picked and not yet read to its end is in Story.unshown."""
from collections import Counter
from collections.abc import Mapping, Set
from dataclasses import dataclass, field, replace

from ..design.ids import BeatId, PersonId, PlaceId, StretchId
from ..economy.state import Hurt
from ..engine.core.ids import CardId, LineKey, OfferId, StoreId
from ..story.state import RaidTold, Result, Said


@dataclass(frozen=True)
class Ended:
    """News of a visit, told once: a job that ended (SC31), or the raids since the last look."""

    result: Result | RaidTold
    hurts: tuple[Hurt, ...]
    """Who was hurt as it ended, and until when."""
    replaced: bool = False
    """A scene's line or a later card's words have taken its place at the top of the work page (ruling 559)."""

    @property
    def at(self) -> int:
        return self.result.at if isinstance(self.result, RaidTold) else self.result.finish.at


@dataclass(frozen=True)
class LastVisit:
    """What the last visit said, but for its scenes."""

    coming_home: tuple[Said, ...] = ()
    ended: tuple[Ended, ...] = ()
    talk: tuple[Said, ...] = ()


STOOD = 20
"""How many lines stand again after a load (SC77). A line of one row is about 34 px, and the tallest strip measured, at 1920 by
1080, is under twenty of them."""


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
    known: Mapping[PersonId, tuple[LineKey, ...]] = field(default_factory=dict[PersonId, tuple[LineKey, ...]])
    """What was known of each person as their page of the Book was last read."""
    ends: frozenset[StretchId] = frozenset()
    """The last open stretches whose end screen the player has gone on from (EN159)."""
    used: frozenset[CardId] = frozenset()
    """The jobs that the player has tapped, opened or put in a mix, Next or a rule: an everyday one among them is new no more (SC24)."""


@dataclass(frozen=True)
class Page:
    looked: Look = field(default_factory=Look)
    notes: tuple[Note, ...] = ()
    """Oldest first."""
    last: LastVisit = field(default_factory=LastVisit)
    unheard: frozenset[LineKey] = frozenset()
    """The lines of `last` that the page hasn't said it has shown: the coming home's, those of `talk` that answered an action, and
    those of `ended`. A new visit doesn't put them away."""
    unseen: frozenset[LineKey] = frozenset()
    """The lines of `last.talk` that go with their visit unless the page says it has shown them: every one a visit told, but
    those that wait, as `unheard` does. One of daily talk is then not said, and can be picked again (ruling 572a)."""
    top_line: Said | None = None
    """The last line of the newest scene read, while no card has finished with words since. A new visit doesn't put it away."""
    unkept: tuple[LineKey, ...] = ()
    """The lines of `last` that aren't in the record of what happened, being held back by an unread scene: once for each time
    each was said."""
    happened: Mapping[BeatId, int] = field(default_factory=dict[BeatId, int])
    """When each scene that nobody has read to its end happened, in seconds since the save began (town/telling.py)."""
    days: tuple[int, ...] = ()
    """The days that have a page of what happened, oldest first. Their lines are no part of the save."""
    stood: tuple[Said, ...] = ()
    """The newest lines that the strip has said (SC77), oldest first, for a page that is loaded again. No visit puts them away."""
    spoke: Mapping[PersonId, tuple[int, ...]] = field(default_factory=dict[PersonId, tuple[int, ...]])
    """Those of `days` with a line of each person's, oldest first."""
    met_order: tuple[PersonId, ...] | None = None
    """Those met, in the order a request first found them so, the player among them. No record of who is met, which is met()'s
    to say. None: a save that no request has put in order."""
    had_used: bool = False
    """What the save had used before Look.used was kept is in it."""


def looked(page: Page, look: Look, dismissed: frozenset[LineKey] = frozenset(), shown: frozenset[LineKey] = frozenset()) -> Page:
    """Only ever adds, so the same twice is the same as once and two devices can't undo each other's."""
    was = page.looked
    now = Look(was.screens | look.screens, was.places | look.places, was.sheets | look.sheets, was.stores | look.stores,
               was.questions | look.questions, was.read | look.read, {**was.cards, **look.cards}, was.people | look.people,
               {**was.known, **look.known}, was.ends | look.ends, was.used | look.used)
    first = shown & (page.unheard | page.unseen)
    groups = (*(e.result.lines for e in page.last.ended), *((s,) for s in page.last.talk))
    seen = replace(page, looked=now, unheard=page.unheard - shown, unseen=page.unseen - shown, notes=tuple(
        replace(n, dismissed=True) if n.said.line in dismissed else n for n in page.notes))
    return stands(seen, groups, first)


def stands(page: Page, groups: tuple[tuple[Said, ...], ...], shown: Set[LineKey]) -> Page:
    """What the strip said of `groups`, a job's words or a scene's each: all of one or two lines, and the last of a longer one. A
    line said again moves to the end."""
    new = tuple(s for lines in groups for s in [t for t in lines if t.text][0 if len(lines) <= 2 else -1:] if s.line in shown)
    again = {s.line for s in new}
    return replace(page, stood=(*(s for s in page.stood if s.line not in again), *new)[-STOOD:])


def own_away(page: Page, written: Set[LineKey]) -> Page:
    """As a visit begins: without what the page itself said in the strip, which stands for the visit that first shows it (1043). That
    is every line but the `written` ones of the sheets."""
    return replace(page, stood=tuple(s for s in page.stood if s.line in written))


def _unheard(page: Page, said: tuple[Said, ...]) -> tuple[Said, ...]:
    return tuple(s for s in said if s.line in page.unheard)


def told(page: Page, began: bool, more: LastVisit, notes: tuple[Said, ...] = (),
         kept: Set[LineKey] = frozenset(), one_of: Set[LineKey] = frozenset()) -> Page:
    """After a visit has spoken. One that `began` puts the last one's words away, but for what is kept until it has been on
    screen (rulings 572a, 577): a coming home, a reply, a finished card's words, a raid line and what a left question brought. A
    line said again takes the place of the one that waited, so no town holds more than one of each. A new coming home takes the
    old one's place. Only one of `one_of` waits: any of them said again takes the place of whichever did."""
    was = page.last
    spoken = tuple(x for e in more.ended for x in e.result.lines if x.text)
    waiting = page.unheard
    if began:
        again = {s.line for s in (*spoken, *more.talk)}
        if again & one_of:
            again, waiting = again | one_of, waiting - one_of
        ends = tuple(owed for e in was.ended if (owed := _owed(e, page.unheard, again)) is not None)
        was = LastVisit(_unheard(page, was.coming_home), ends, tuple(s for s in _unheard(page, was.talk) if s.line not in again))
    talked = {s.line for s in more.talk if s.text}
    unseen = (frozenset[LineKey]() if began else page.unseen) | (talked - kept)
    unheard = waiting | {s.line for s in spoken} | (talked & kept)
    if more.coming_home:
        unheard = unheard - {s.line for s in was.coming_home} | {s.line for s in more.coming_home}
    ended, top = was.ended, page.top_line
    if any(_worded(e) for e in more.ended):
        ended, top = tuple(replace(e, replaced=True) for e in ended), None
    last = LastVisit(more.coming_home or was.coming_home, tuple(sorted(ended + more.ended, key=lambda e: e.at)), was.talk + more.talk)
    said = (*more.coming_home, *(s for e in more.ended for s in e.result.lines), *more.talk)
    unkept = _still((*page.unkept, *(s.line for s in said if s.text)), last)
    return replace(page, last=last, top_line=top, unheard=unheard, unseen=unseen, unkept=unkept, notes=page.notes + tuple(Note(n) for n in notes))


def _owed(ended: Ended, unheard: Set[LineKey], again: Set[LineKey]) -> Ended | None:
    """What of a job's end still waits to be on screen."""
    if not any(s.line in unheard for s in ended.result.lines):
        return None
    lines = tuple(s for s in ended.result.lines if s.line not in again)
    return replace(ended, result=replace(ended.result, lines=lines)) if lines else None


def _still(unkept: tuple[LineKey, ...], last: LastVisit) -> tuple[LineKey, ...]:
    """Without what `last` has put away: it can't be on screen any more."""
    left = Counter(s.line for s in (*last.coming_home, *(s for e in last.ended for s in e.result.lines), *last.talk))
    out = list[LineKey]()
    for key in unkept:
        if left[key]:
            left[key] -= 1
            out.append(key)
    return tuple(out)


def _worded(ended: Ended) -> bool:
    return any(s.text for s in ended.result.lines)


def replied(page: Page, lines: tuple[Said, ...]) -> Page:
    """After an action has been answered with `lines`. They stay until the page says it has shown them, since its answer can be lost."""
    return replace(page, last=replace(page.last, talk=page.last.talk + lines), unheard=page.unheard | {s.line for s in lines},
                   unkept=page.unkept + tuple(s.line for s in lines if s.text))
