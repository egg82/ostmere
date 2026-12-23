"""What is said besides scenes: chatter, nags and raid lines, and the journal pages and screen notes (EN12, EN68, EN72, EN80). A
slot's lines are tried from the latest stretch back (design/compile/story.py `by_place`)."""
from collections.abc import Set
from dataclasses import dataclass, replace
from itertools import groupby

from ..design.ids import PlaceId
from ..design.records import Line, Slot
from ..engine.core.ids import LineKey, StoreId
from .lines import speaks, versions
from .reading import Working
from .results import said
from .state import Said

CHATTER, NAGS = 2, 1
"""The most of each in one visit (EN72)."""

type Raid = tuple[PlaceId, StoreId | None, int]


@dataclass(frozen=True)
class Talked:
    lines: tuple[Said, ...] = ()
    """Chatter, then the nag, then a line for each raid."""
    notes: tuple[Said, ...] = ()


def talk(work: Working, raids: tuple[Raid, ...], began: bool) -> Talked:
    """A visit that `began` has chatter, a nag and the raids. Pages and notes are written whenever the story moves."""
    chatter = _say(work, _of_this_act(work, _fresh(work, Slot.CHATTER))[:CHATTER]) if began else ()
    nags = _say(work, _fresh(work, Slot.NAG)[:NAGS]) if began else ()
    pages = _say(work, _in_story_order(work, _fresh(work, Slot.JOURNAL)))
    notes = _say(work, _in_story_order(work, _fresh(work, Slot.SCREEN)))
    once = frozenset(x.line for x in (*chatter, *nags, *notes))
    if once or pages:
        work.change(replace(work.story, said=work.story.said | once, journal=(*work.story.journal, *pages)))
    told = tuple(line for raid in raids for line in _say(work, _raid_line(_as_told(work, raid)))) if began else ()
    return Talked((*chatter, *nags, *told), notes)


def _fresh(work: Working, slot: Slot) -> list[Line]:
    """Each line of a slot that holds, has words and hasn't been said. Lines of one stretch with one `seq` are versions of one
    line (EN71), so once any of them has been said, none plays."""
    heard: Set[LineKey] = work.story.said | {page.line for page in work.story.journal}
    found = list[Line]()
    for _, group in groupby(work.catalogue.lines.get(slot, ()), key=lambda line: (line.stretch, line.seq)):
        mine = tuple(group)
        if any(line.id in heard for line in mine):
            continue
        line = next((line for line in mine if speaks(line, work.facts)), None)
        if line is not None and line.text:
            found.append(line)
    return found


def _of_this_act(work: Working, lines: list[Line]) -> list[Line]:
    """An act's chatter stops when the next act opens."""
    acts = {s.id: s.act for s in work.catalogue.stretches}
    now = max((acts[s] for s in work.story.opened), default=0)
    return [line for line in lines if acts[line.stretch] == now]


def _in_story_order(work: Working, lines: list[Line]) -> list[Line]:
    order = {s.id: s.order for s in work.catalogue.stretches}
    return sorted(lines, key=lambda line: (order[line.stretch], line.seq))


def _say(work: Working, lines: list[Line]) -> tuple[Said, ...]:
    """Every one is filled before any of them sets anything. What is said is kept as filled here, a page for good (EN80)."""
    spoken = tuple(said(work, line) for line in lines)
    for line in lines:
        work.put(line.sets)
    return spoken


def _raid_line(work: Working) -> list[Line]:
    """The latest stretch's that holds (EN68). It plays again for another raid."""
    return [line for line in versions(work.catalogue, Slot.RAID, work.facts) if line.text][:1]


def _as_told(work: Working, raid: Raid) -> Working:
    """The save as one raid's line reads it: what that raid took, and from where. Item S1 sets it; until then it is the save as
    it is, where nothing says what a raid took and so no raid line holds."""
    return work
