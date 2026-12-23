"""Looking in: the calendar, then the story a step at a time, the economy applying what each step asks before the next. Time has
already been brought up to `now`."""
from dataclasses import dataclass, replace

from ..design.catalogue import Catalogue
from ..economy.steps import Change, Reopen
from ..story import steps
from ..story.reading import Working
from ..story.scenes import Ask
from ..story.state import Progress, Result, Said, Scene
from ..story.steps import Arrival, Told
from .calendar import LONG_AWAY, Asks, look_in, since
from .known import Rest, Seam
from .save import Save


@dataclass(frozen=True)
class LookedIn:
    save: Save
    began: bool
    """False: this is still the last visit, and only what a card that finished in it brought is told."""
    away: int = 0
    home: tuple[Said, ...] = ()
    scenes: tuple[Scene, ...] = ()
    results: tuple[Result, ...] = ()
    lines: tuple[Said, ...] = ()


def visit(save: Save, catalogue: Catalogue, now: int, asks: Asks, seam: Seam) -> LookedIn:
    last = save.calendar.last_seen
    look = look_in(save.calendar, now, asks)
    save = replace(save, calendar=look.calendar)
    if not look.began and not save.story.owed:
        return LookedIn(save, False)
    calendar = look.calendar
    arrival = Arrival(since(calendar), look.began and calendar.away >= LONG_AWAY, calendar.just_back, look.after_night,
                      save.economy.raids.untold, last, look.began)
    save = _settled(save, catalogue, seam)
    told, progress = list[Told](), None
    while not told or told[-1].more:
        step, save = _step(save, catalogue, arrival, progress, seam)
        told.append(step)
        progress = step.progress
    return LookedIn(save, look.began, calendar.away, told[0].home, tuple(s for t in told for s in t.scenes),
                    tuple(r for t in told for r in t.results), tuple(line for t in told for line in t.lines))


def _step(save: Save, catalogue: Catalogue, arrival: Arrival, progress: Progress | None, seam: Seam) -> tuple[Told, Save]:
    known = seam.known(save.economy, catalogue)
    rest = Rest(save.calendar, known)
    facts = Working(save.story, catalogue, rest, arrival.now).facts
    told = steps.arrive(save.story, catalogue, facts, arrival, progress, known.store)
    save = replace(save, story=told.story)
    if not told.asks:
        return told, save
    after = Working(save.story, catalogue, rest, arrival.now).facts
    step = seam.apply(save.economy, catalogue, after, tuple(_change(ask) for ask in told.asks))
    return told, _settled(replace(save, economy=step.economy), catalogue, seam)


def _change(ask: Ask) -> Change:
    return Reopen(ask) if isinstance(ask, str) else ask


def _settled(save: Save, catalogue: Catalogue, seam: Seam) -> Save:
    """What a change to the calendar or the economy settles in the story."""
    rest = Rest(save.calendar, seam.known(save.economy, catalogue))
    return replace(save, story=steps.settle(save.story, catalogue, rest, since(save.calendar)).story)
