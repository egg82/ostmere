"""What is said besides scenes: chatter, nags and raid lines, and the journal pages and screen notes (EN12, EN68, EN72, EN80). A
slot's lines are tried from the latest stretch back (design/compile/story.py `by_place`)."""
from collections.abc import Iterator, Sequence, Set
from dataclasses import dataclass, replace
from functools import cache
from itertools import islice

from ..design.cards import Sets
from ..design.catalogue import Catalogue
from ..design.conditions import Atom, Condition, Fact, Facts, Not, Op
from ..design.evaluate import holds
from ..design.ids import PlaceId, StretchId
from ..design.records import Line, Slot
from ..design.saying.versions import speaks, versions
from ..engine.core.ids import LineKey, StoreId
from .lines import UNKNOWN, fill
from .reading import Working
from .results import said
from .state import RaidSaid, Said, Story

CHATTER, NAGS = 2, 1
"""The most of each in one visit (EN72)."""
ONCE_SHOWN = (Slot.CHATTER, Slot.NAG)
"""Daily talk. A line of it with words is said, and sets what it sets, once it has been on screen (rulings 572a, 577)."""

NO_CART = ("larder", "town")
"""Values of `raid_took` that only a line which names them tells of. Every other line speaks of a cart (format.md, `raid`)."""

type Raid = tuple[PlaceId, StoreId | None, int]


@dataclass(frozen=True)
class Talked:
    lines: tuple[Said, ...] = ()
    """The nag, then chatter, then the raid line."""
    notes: tuple[Said, ...] = ()


class _Pass:
    """The facts for one pass over thousands of lines: each name is asked once, and no line's answer is kept, since filing it to
    be forgotten costs more than reading it again."""

    def __init__(self, work: Working) -> None:
        self._value = cache(work.facts.value)

    def holds(self, when: Condition) -> bool:
        return holds(when, self._value)


def talk(work: Working, raids: tuple[Raid, ...], began: bool, with_scene: bool) -> Talked:
    """A visit that `began` has chatter, a nag and, if there were raids, one line (`_in_one_line`). Pages and notes are written whenever the story moves."""
    chatter = _say(work, _chatter(work, with_scene)) if began else ()
    nags = _say(work, list(islice(_fresh(work, Slot.NAG, work.story.opened), NAGS))) if began else ()
    pages = _say(work, _in_story_order(work, list(_fresh(work, Slot.JOURNAL, work.story.opened))))
    notes = _say(work, _in_story_order(work, list(_fresh(work, Slot.SCREEN, work.story.opened))))
    told = _say(work, _raid_line(work)) if began and raids else ()
    if told:
        work.change(replace(work.story, raid_waits=RaidSaid(told[0].line, _in_one_line(raids))))
    once = frozenset(x.line for x in (*chatter, *nags, *notes))
    if once or pages:
        work.change(replace(work.story, said=work.story.said | once, journal=(*work.story.journal, *pages)))
    return Talked((*nags, *chatter, *told), notes)


def _chatter(work: Working, with_scene: bool) -> list[Line]:
    """One that is ready is left for the next visit, but a visit without a scene says one even if it's the last. A line with no
    words is nothing to say: it only sets, and isn't counted."""
    ready, picked = 0, list[Line]()
    for line in _fresh(work, Slot.CHATTER, _this_act(work)):
        ready += bool(line.text)
        picked.append(line)
        if ready > CHATTER:
            break
    says = [line for line in picked if line.text][:max(0 if with_scene else 1, ready - 1)]
    return [line for line in picked if not line.text or line in says]


def unsaid(story: Story, catalogue: Catalogue, lines: Set[LineKey]) -> Story:
    """Daily talk among `lines` was never on screen, so none of it has been said (ruling 572a)."""
    once = {x.id for slot in ONCE_SHOWN for mine in catalogue.line_versions[slot] for x in mine}
    return replace(story, said=story.said - (lines & once))


def raid_heard(story: Story, lines: Set[LineKey]) -> tuple[Story, int]:
    """If the raid line that waits is among `lines`, which have been on screen, it has had its turn. With how many raids it told,
    0 if it isn't."""
    waits = story.raid_waits
    if waits is None or waits.line not in lines:
        return story, 0
    turns = {**story.raid_turns, waits.line: story.raid_turns.get(waits.line, 0) + 1}
    return replace(story, raid_waits=None, raid_turns=turns), waits.raids


def raid_lines(catalogue: Catalogue) -> frozenset[LineKey]:
    return frozenset(x.id for mine in catalogue.line_versions[Slot.RAID] for x in mine)


def shown_sets(catalogue: Catalogue, lines: Sequence[LineKey]) -> tuple[Sets, ...]:
    """What the daily talk among `lines` sets, now that it has been on screen (ruling 577), in the order of `lines`."""
    mine = {x.id: x.sets for slot in ONCE_SHOWN for versions_ in catalogue.line_versions[slot] for x in versions_}
    return tuple(sets for line in lines if (sets := mine.get(line)))


def kept_lines(catalogue: Catalogue) -> frozenset[LineKey]:
    """Every line that waits until it has been on screen: a raid's, and what a left question brings (ruling 577)."""
    return frozenset((*raid_lines(catalogue), *(x.id for q in catalogue.questions for x in catalogue.lines.get(f"{q}=left", ()))))


def _fresh(work: Working, slot: Slot, stretches: Set[StretchId]) -> Iterator[Line]:
    """Each line of a slot that holds, has words or sets something, and hasn't been said, from `stretches` alone. Once any version of a line has
    been said, none plays. One with a number that nobody knows yet waits for it, and no other version takes its place (ruling 428)."""
    heard: Set[LineKey] = work.story.said | {page.line for page in work.story.journal}
    facts = _Pass(work)
    for mine in work.catalogue.line_versions[slot]:
        if mine[0].stretch not in stretches or any(line.id in heard for line in mine):
            continue
        line = next((line for line in mine if speaks(line, facts)), None)
        if line is not None and (line.text or line.sets) and UNKNOWN not in fill(work, line):
            yield line


def _this_act(work: Working) -> frozenset[StretchId]:
    """The opened stretches of the latest act to have opened: an act's chatter stops when the next act opens."""
    opened = [s for s in work.catalogue.stretches if s.id in work.story.opened]
    now = max((s.act for s in opened), default=0)
    return frozenset(s.id for s in opened if s.act == now)


def _in_story_order(work: Working, lines: list[Line]) -> list[Line]:
    order = {s.id: s.order for s in work.catalogue.stretches}
    return sorted(lines, key=lambda line: (order[line.stretch], line.seq))


def _say(work: Working, lines: list[Line]) -> tuple[Said, ...]:
    """Every one is filled before any of them sets anything. What is said is kept as filled here, a page for good (EN80). One with no
    words shows nothing, but counts as said and does what it sets (ruling 427): iii-5 can't be reached without."""
    spoken = tuple(said(work, line) for line in lines if line.text)
    if silent := frozenset(line.id for line in lines if not line.text):
        work.change(replace(work.story, said=work.story.said | silent))
    for line in lines:
        if not (line.text and line.where in ONCE_SHOWN):
            work.put(line.sets)
    return spoken


def _in_one_line(raids: Sequence[Raid]) -> int:
    """How many of them it tells, the oldest first: one on the road, or all on the closed gate that came before the next on the road."""
    return next((n for n, (place, _, _) in enumerate(raids) if place != "town"), len(raids)) or 1


def of_a_raid(catalogue: Catalogue, facts: Facts) -> list[Line]:
    """Those that can tell of the raid that waits first, of the latest stretch that has one."""
    took = facts.value((Fact.STATE, "raid_took"))
    held = [line for line in versions(catalogue, Slot.RAID, facts, lambda line: took not in NO_CART or _names(line.when, took)) if line.text]
    return [line for line in held if line.stretch == held[0].stretch]


def _raid_line(work: Working) -> list[Line]:
    """The one said least often, the first in order (EN68, ruling 599.5). It plays again for another raid."""
    return sorted(of_a_raid(work.catalogue, work.facts), key=lambda line: work.story.raid_turns.get(line.id, 0))[:1]


def _names(when: Condition, took: object) -> bool:
    """It asks for that value of `raid_took`."""
    if isinstance(when, Atom):
        return (when.name, when.op, when.against) == ("raid_took", Op.IS, took)
    return not isinstance(when, Not) and any(_names(part, took) for part in when.parts)
