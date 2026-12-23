"""What finished jobs come to in words, each after the scene its stage brought (EN22)."""
from dataclasses import replace

from ..design.ids import BeatId
from ..design.records import Beat, Line
from ..design.scenes.landing import landing
from .lines import fill, versions
from .reading import Working
from .state import HANDED, Finish, Result, Said


def tell(work: Working, after: BeatId | None = None) -> tuple[Result, ...]:
    """Every finish that waits for no scene, oldest first, `after` being the scene that has just played. They are owed no longer."""
    ready = tuple(f for f in work.story.owed if not _waits(work, f, after))
    if not ready:
        return ()
    work.change(replace(work.story, owed=tuple(f for f in work.story.owed if f not in ready)))
    return tuple(_result(work, finish, after) for finish in ready)


def _waits(work: Working, finish: Finish, after: BeatId | None) -> bool:
    return any(_to_come(work, beat) for beat in landing(work.catalogue, finish.card, finish.stage) if beat.id != after)


def _to_come(work: Working, beat: Beat) -> bool:
    if beat.id in work.story.dropped:
        return False
    return (beat.repeats or beat.id not in work.story.seen) and work.facts.holds(beat.when)


def _result(work: Working, finish: Finish, after: BeatId | None) -> Result:
    """A stage's own lines play once a game, and an outcome's each time."""
    once = tuple(x for x in versions(work.catalogue, f"{finish.card}@{finish.stage}", work.facts) if x.id not in work.story.said)
    ended = versions(work.catalogue, f"{finish.card}={finish.outcome}", work.facts) if finish.outcome is not None else ()
    spoken = tuple(said(work, line) for line in (*once, *ended) if line.text)
    if once:
        work.change(replace(work.story, said=work.story.said | {line.id for line in once}))
    for line in (*once, *ended):
        work.put(line.sets)
    return Result(finish, spoken, after)


def said(work: Working, line: Line, words: str | None = None) -> Said:
    """Every line that is said is made here, and has its day from the start."""
    return Said(line.id, fill(work, line) if words is None else words, _day(work))


def _day(work: Working) -> int:
    """Dawns since the hand-over (rulings 449 and 420). Until it is made, 0 on the second day of the stretch that it ends and -1 before."""
    second = next((s.second_day for s in work.catalogue.stretches if s.second_day is not None), None)
    if second is None or HANDED in work.story.since:
        return work.now.dawn
    return 0 if work.facts.holds(second) else -1
