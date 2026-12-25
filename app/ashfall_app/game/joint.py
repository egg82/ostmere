"""How a change in one half of a save reaches the other: the facts both read, what the story asks of the economy, and what either
settles in the story."""
from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import lru_cache

from ..design.catalogue import Catalogue
from ..design.conditions import Facts
from ..economy import arcana
from ..economy.state import Economy
from ..economy.steps import Change, Reopen
from ..economy.stores import stocked
from ..story import steps
from ..story.reading import READ, Working
from ..story.scenes import Ask
from ..story.state import Story
from ..story.steps import Told
from .calendar import Calendar, since
from .handover import move as handover
from .known import Known, Rest, Seam
from .save import Save


def taken_in(save: Save, catalogue: Catalogue, told: Told, seam: Seam) -> tuple[Told, Save]:
    """The story's step kept, and what it asks applied by the economy. A scene is told with what of its gifts went into piles."""
    save = replace(save, story=told.story)
    if not told.asks:
        return told, save
    step = seam.apply(save.economy, catalogue, facts_of(save, catalogue, seam), tuple(_change(ask) for ask in told.asks))
    if told.scenes and step.piled:
        told = steps.piled(told, step.piled)
    return told, settled(replace(save, economy=step.economy, story=told.story), catalogue, seam)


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
        read = (getattr(self.story, part) for part in READ)
        return id(self.economy), id(self.calendar), id(self.catalogue), id(self.known), *map(id, read)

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
    if (economy := stocked(save.economy, catalogue)) is not save.economy:
        save = replace(save, economy=economy)
    while True:
        story = steps.settle(save.story, catalogue, _rest(save, catalogue, seam), since(save.calendar)).story
        if story is save.story:
            break
        save = replace(save, story=story)
    if handover.due(save, catalogue):
        moved = handover.hand_over(save, catalogue, lambda now: seam.town(now.economy, catalogue, facts_of(now, catalogue, seam)))
        return settled(moved, catalogue, seam)
    save = handover.chosen_late(save, catalogue)
    level = seam.known(save.economy, catalogue).arcana()
    return replace(save, economy=arcana.keep_level(save.economy, arcana.COUNTS_FROM in story.opened, level))
