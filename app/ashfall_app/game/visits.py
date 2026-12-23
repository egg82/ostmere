"""Looking in: the calendar, then the story a step at a time, the economy applying what each step asks before the next. Time has
already been brought up to `now`."""
from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import lru_cache

from ..design.catalogue import Catalogue
from ..design.conditions import Facts
from ..economy import arcana
from ..economy.state import Economy
from ..economy.steps import CardsShown, Change, RaidsTold, Reopen
from ..story import steps
from ..story.reading import Working
from ..story.scenes import Ask
from ..story.state import Progress, Result, Said, Scene, Story
from ..story.steps import Arrival, Told
from .calendar import LONG_AWAY, Asks, Calendar, look_in, since
from .known import Known, Rest, Seam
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
    return taken_in(save, catalogue, told, seam)


def taken_in(save: Save, catalogue: Catalogue, told: Told, seam: Seam) -> tuple[Told, Save]:
    """The story's step kept, and what it asks applied by the economy. A scene is told with what of its gifts went into piles."""
    save = replace(save, story=told.story)
    if not told.asks:
        return told, save
    step = seam.apply(save.economy, catalogue, facts_of(save, catalogue, seam), tuple(_change(ask) for ask in told.asks))
    if told.scenes and step.piled:
        told = steps.piled(told, step.piled)
    return told, settled(replace(save, economy=step.economy, story=told.story), catalogue, seam)


def _shown(save: Save, catalogue: Catalogue, began: bool, seam: Seam) -> Save:
    """What the economy learns the player has now been told and shown."""
    cards = seam.known(save.economy, catalogue).on_screen(facts_of(save, catalogue, seam))
    changes: tuple[Change, ...] = (*((RaidsTold(),) if began and save.economy.raids.untold else ()), *((CardsShown(cards),) if cards else ()))
    if not changes:
        return save
    step = seam.apply(save.economy, catalogue, facts_of(save, catalogue, seam), changes)
    return settled(replace(save, economy=step.economy), catalogue, seam)


def facts_of(save: Save, catalogue: Catalogue, seam: Seam) -> Facts:
    return working(save, catalogue, seam).facts


def working(save: Save, catalogue: Catalogue, seam: Seam) -> Working:
    return Working(save.story, catalogue, _rest(save, catalogue, seam), since(save.calendar))


@dataclass(frozen=True, eq=False)
class _Measured:
    """All that a measure is made from, by which very objects they are. Each is held, so that no new one can take an old one's
    place, and none is ever changed where it stands: whatever differs in a save is a new object."""

    economy: Economy
    story: Story
    calendar: Calendar
    catalogue: Catalogue
    known: Callable[[Economy, Catalogue], Known]

    def _ids(self) -> tuple[int, ...]:
        return id(self.economy), id(self.story), id(self.calendar), id(self.catalogue), id(self.known)

    def __hash__(self) -> int:
        return hash(self._ids())

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _Measured) and self._ids() == other._ids()


def _rest(save: Save, catalogue: Catalogue, seam: Seam) -> Rest:
    return _rest_of(_Measured(save.economy, save.story, save.calendar, catalogue, seam.known))


@lru_cache(maxsize=1)
def _rest_of(made: _Measured) -> Rest:
    """What is counted is worked out from facts without any counts: the rules that read one are the economy's to answer meanwhile.
    Measuring reads the whole town, and a step ends on the save that the next begins with."""
    known, now = made.known(made.economy, made.catalogue), since(made.calendar)
    bare = Working(made.story, made.catalogue, Rest(made.calendar, known), now).facts
    return Rest(made.calendar, known, known.measured(bare))


def _change(ask: Ask) -> Change:
    return Reopen(ask) if isinstance(ask, str) else ask


def settled(save: Save, catalogue: Catalogue, seam: Seam) -> Save:
    """What a change to the calendar or the economy settles in the story, and the level kept as a stretch opens (EN84). To be
    called after every such change, and once as a save is loaded, before time moves."""
    while True:
        story = steps.settle(save.story, catalogue, _rest(save, catalogue, seam), since(save.calendar)).story
        if story is save.story:
            break
        save = replace(save, story=story)
    level = seam.known(save.economy, catalogue).arcana()
    return replace(save, economy=arcana.keep_level(save.economy, arcana.COUNTS_FROM in story.opened, level))
