"""Looking in: the calendar, then the story a step at a time, the economy applying what each step asks before the next. Time has
already been brought up to `now`."""
from dataclasses import dataclass, replace

from ..design.catalogue import Catalogue
from ..design.conditions import Facts
from ..economy import arcana
from ..economy.steps import CardsShown, Change, RaidsTold, Reopen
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
    save = settled(save, catalogue, seam)
    told, progress = list[Told](), None
    while not told or told[-1].more:
        step, save = _step(save, catalogue, arrival, progress, seam)
        told.append(step)
        progress = step.progress
    save = _shown(save, catalogue, look.began, seam)
    return LookedIn(save, look.began, calendar.away, told[0].home, tuple(s for t in told for s in t.scenes),
                    tuple(r for t in told for r in t.results), tuple(line for t in told for line in t.lines))


def _step(save: Save, catalogue: Catalogue, arrival: Arrival, progress: Progress | None, seam: Seam) -> tuple[Told, Save]:
    known, facts = seam.known(save.economy, catalogue), facts_of(save, catalogue, seam)
    told = steps.arrive(save.story, catalogue, facts, arrival, progress, lambda store: known.store(store, facts))
    return told, taken_in(save, catalogue, told, seam)


def taken_in(save: Save, catalogue: Catalogue, told: Told, seam: Seam) -> Save:
    """The story's step kept, and what it asks applied by the economy."""
    save = replace(save, story=told.story)
    return _apply(save, catalogue, tuple(_change(ask) for ask in told.asks), seam) if told.asks else save


def _shown(save: Save, catalogue: Catalogue, began: bool, seam: Seam) -> Save:
    """What the economy learns the player has now been told and shown."""
    cards = seam.known(save.economy, catalogue).on_screen(facts_of(save, catalogue, seam))
    changes: tuple[Change, ...] = (*((RaidsTold(),) if began and save.economy.raids.untold else ()), *((CardsShown(cards),) if cards else ()))
    return _apply(save, catalogue, changes, seam) if changes else save


def _apply(save: Save, catalogue: Catalogue, changes: tuple[Change, ...], seam: Seam) -> Save:
    step = seam.apply(save.economy, catalogue, facts_of(save, catalogue, seam), changes)
    return settled(replace(save, economy=step.economy), catalogue, seam)


def facts_of(save: Save, catalogue: Catalogue, seam: Seam) -> Facts:
    rest = Rest(save.calendar, seam.known(save.economy, catalogue))
    return Working(save.story, catalogue, rest, since(save.calendar)).facts


def _change(ask: Ask) -> Change:
    return Reopen(ask) if isinstance(ask, str) else ask


def settled(save: Save, catalogue: Catalogue, seam: Seam) -> Save:
    """What a change to the calendar or the economy settles in the story, and the level kept as a stretch opens (EN84). To be
    called after every such change, and once as a save is loaded, before time moves."""
    known = seam.known(save.economy, catalogue)
    story = steps.settle(save.story, catalogue, Rest(save.calendar, known), since(save.calendar)).story
    return replace(save, story=story, economy=arcana.keep_level(save.economy, arcana.COUNTS_FROM in story.opened, known.arcana()))
