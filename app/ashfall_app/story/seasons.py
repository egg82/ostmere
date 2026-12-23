"""Until the ending the story turns the seasons (EN63). A scene that sets `season` turns it, and a `days:` of another scene in its `when`
is that sign's count. The old season's scenes that it waits for are named in the same `when`."""
from dataclasses import dataclass, replace
from functools import lru_cache

from ..design.catalogue import Catalogue
from ..design.conditions import Condition, Fact, Join, Name, Not, Op, Value
from ..design.evaluate import holds
from ..design.ids import BeatId
from ..design.records import Beat
from .reading import SEASON, Working
from .state import Season, Since, Story


@dataclass(frozen=True)
class Count:
    sign: BeatId
    days: int


@dataclass(frozen=True, eq=False)
class _ById:
    """A catalogue by which object it is."""

    catalogue: Catalogue

    def __hash__(self) -> int:
        return id(self.catalogue)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _ById) and other.catalogue is self.catalogue


def can_play(beat: Beat, work: Working) -> bool:
    """Its `when`. For a scene that turns the season, a sign's days go no further than the last one the player looked in on, so a count
    that ran out while they were away ends at the light after they are back."""
    if SEASON not in beat.sets:
        return work.facts.holds(beat.when)
    return holds(beat.when, lambda name: _counted(work, name))


def looked_in(story: Story, now: Since) -> Story:
    """At a dawn: somebody looked in on the day that has just ended."""
    return replace(story, season=replace(story.season, looked_in=now.dawn - 1))


def clocked(work: Working) -> Story:
    """The story with what its clock shows brought up to now. The first count to run out is the one that shows."""
    story = work.story
    ends = min((story.seen[c.sign].dawn + c.days for beat, found in counts(work.catalogue) if _may_turn(beat, story)
                for c in found if c.sign in story.seen and story.seen[c.sign].dawn >= story.season.turned.dawn), default=None)
    phase = Season.COUNTING if ends is not None and work.now.dawn < ends else Season.HELD
    clock = replace(story.season, ends_dawn=ends, phase=phase)
    return story if clock == story.season else replace(story, season=clock)


def _may_turn(beat: Beat, story: Story) -> bool:
    return beat.id not in story.seen and beat.id not in story.dropped and beat.stretch in story.opened


def _counted(work: Working, name: Name) -> Value | frozenset[str]:
    got, sign = work.facts.value(name), work.story.seen.get(BeatId(name[1]))
    if name[0] is not Fact.DAYS or sign is None:
        return got
    assert isinstance(got, int)
    return min(got, work.story.season.looked_in + 1 - sign.dawn)


def counts(catalogue: Catalogue) -> tuple[tuple[Beat, tuple[Count, ...]], ...]:
    """Every scene that turns the season on a sign's count, with its counts."""
    return _counts(_ById(catalogue))


@lru_cache(maxsize=2)
def _counts(key: _ById) -> tuple[tuple[Beat, tuple[Count, ...]], ...]:
    beats = key.catalogue.beats
    turning = ((beat, tuple(c for c in _in(beat.when) if c.sign in beats)) for beat in beats.values() if SEASON in beat.sets)
    return tuple((beat, found) for beat, found in turning if found)


def _in(when: Condition) -> tuple[Count, ...]:
    if isinstance(when, Join):
        return tuple(count for part in when.parts for count in _in(part))
    if isinstance(when, Not) or when.fact is not Fact.DAYS or when.op is not Op.AT_LEAST:
        return ()
    assert isinstance(when.against, int)
    return (Count(BeatId(when.name), when.against),)
