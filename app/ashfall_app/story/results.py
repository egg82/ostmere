"""What finished jobs come to in words, each before the scenes its stage brought or, for a line with `after_scene`, after them (EN22)."""
from collections.abc import Set
from dataclasses import replace

from ..design.ids import BeatId
from ..design.records import Beat, Line
from ..design.saying.versions import versions
from ..design.scenes.landing import landing
from ..engine.core.ids import LineKey
from .lines import fill
from .reading import Working
from .state import HANDED, Finish, Result, Said


def begin(work: Working, plays: Set[BeatId]) -> tuple[tuple[Result, ...], tuple[Finish, ...]]:
    """As a visit begins, every finish that hasn't been told, oldest first, and those of them whose lines after the scene are still to
    come: `plays`, the scenes of this visit, has one that its stage brought. With none there, all its lines are told here."""
    fresh = _fresh(work)
    late = tuple(f for f in fresh if _brought(work, f) & plays)
    _worded(work, fresh, ())
    return tuple(_result(work, f, (False,) if f in late else (False, True), None) for f in fresh), late


def after(work: Working, late: tuple[Finish, ...], plays: Set[BeatId]) -> tuple[tuple[Result, ...], tuple[Finish, ...]]:
    """The lines after the scene of each of `late` that has none left among `plays`, and the others of `late`."""
    ready = tuple(f for f in late if not _brought(work, f) & plays)
    told = tuple(_result(work, f, (True,), _last_unread(work, f)) for f in ready)
    return tuple(r for r in told if r.lines), tuple(f for f in late if f not in ready)


def finished_by(work: Working, scene: BeatId, played: tuple[BeatId, ...]) -> tuple[Result, ...]:
    """Every finish that came of `scene`, the last of `played`, but for one that has a scene to come: the next look tells the two together."""
    fresh = tuple(f for f in _fresh(work) if not _waits(work, f, played))
    _worded(work, fresh, played)
    return tuple(_result(work, f, (False, True), scene) for f in fresh)


def _fresh(work: Working) -> tuple[Finish, ...]:
    return tuple(f for f in work.story.owed if f not in work.story.worded)


def _worded(work: Working, told: tuple[Finish, ...], played: tuple[BeatId, ...]) -> None:
    """A finish is owed until its lines are told and no scene of its stage is to come."""
    story = work.story
    worded = {*story.worded, *told}
    owed = tuple(f for f in story.owed if f not in worded or _waits(work, f, played))
    left = tuple(f for f in owed if f in worded)
    if (owed, left) != (story.owed, story.worded):
        work.change(replace(story, owed=owed, worded=left))


def _waits(work: Working, finish: Finish, played: tuple[BeatId, ...]) -> bool:
    return any(_to_come(work, beat) for beat in landing(work.catalogue, finish.card, finish.stage) if beat.id not in played)


def _to_come(work: Working, beat: Beat) -> bool:
    if beat.id in work.story.dropped:
        return False
    return (beat.repeats or beat.id not in work.story.seen) and work.facts.holds(beat.when)


def _brought(work: Working, finish: Finish) -> frozenset[BeatId]:
    return frozenset(beat.id for beat in landing(work.catalogue, finish.card, finish.stage))


def _last_unread(work: Working, finish: Finish) -> BeatId | None:
    brought = _brought(work, finish)
    return next((s.beat for s in reversed(work.story.unshown) if s.beat in brought), None)


def _result(work: Working, finish: Finish, sides: tuple[bool, ...], scene: BeatId | None) -> Result:
    """Its lines whose `after_scene` is in `sides`. A stage's own play once a game, and an outcome's each time."""
    once = tuple(x for x in versions(work.catalogue, f"{finish.card}@{finish.stage}", work.facts)
                 if x.after_scene in sides and x.id not in work.story.said)
    ended = versions(work.catalogue, f"{finish.card}={finish.outcome}", work.facts) if finish.outcome is not None else ()
    ended = tuple(x for x in ended if x.after_scene in sides)
    spoken = tuple(said(work, line) for line in (*once, *ended) if line.text)
    if once:
        work.change(replace(work.story, said=work.story.said | {line.id for line in once}))
    for line in (*once, *ended):
        work.put(line.sets)
    return Result(finish, spoken, scene)


def said(work: Working, line: Line, words: str | None = None) -> Said:
    """Every line that is said is made here, and has its day from the start."""
    return Said(line.id, fill(work, line) if words is None else words, _day(work))


def once(work: Working, key: LineKey, words: str) -> Said:
    """A line that is no record of the sheets, which the caller says only while `key` isn't among what has been said."""
    work.change(replace(work.story, said=work.story.said | {key}))
    return Said(key, words, _day(work))


def _day(work: Working) -> int:
    """Dawns since the hand-over (rulings 449 and 420). Until it is made, 0 on the second day of the stretch that it ends and -1 before."""
    second = next((s.second_day for s in work.catalogue.stretches if s.second_day is not None), None)
    if second is None or HANDED in work.story.since:
        return work.now.dawn
    return 0 if work.facts.holds(second) else -1
