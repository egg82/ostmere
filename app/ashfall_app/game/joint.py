"""How a change in one half of a save reaches the other: the facts both read, what the story asks of the economy, and what either
settles in the story."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from functools import lru_cache

from ..design.catalogue import Catalogue
from ..design.conditions import Value
from ..design.facts import KeptFacts
from ..design.ids import BeatId, StateId
from ..design.until_change.same import Same
from ..economy import arcana, crews_mixes
from ..economy.nights.jars import JARS, brought
from ..economy.saying import mix_names
from ..economy.state import Economy
from ..economy.steps import Change, Reopen
from ..economy.stores import stocked
from ..story import steps
from ..story.reading import READ, Working
from ..story.scenes import Ask
from ..story.state import CREWS_JOBS, MIX_NAMES, Since, Story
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


def facts_of(save: Save, catalogue: Catalogue, seam: Seam) -> KeptFacts:
    return working(save, catalogue, seam).facts


def working(save: Save, catalogue: Catalogue, seam: Seam) -> Working:
    rest = _rest(save, catalogue, seam)
    return Working(save.story, catalogue, rest, since(save.calendar), facts=_facts(save.story, catalogue, rest, save.calendar))


def facts_with(save: Save, story: Story, catalogue: Catalogue, seam: Seam) -> KeptFacts:
    """Were the story this one, with all that is counted as the save has it: no town is settled."""
    return Working(story, catalogue, _rest(save, catalogue, seam), since(save.calendar)).facts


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


@lru_cache(maxsize=4)
def _rest_of(made: _Measured) -> Rest:
    """What is counted is worked out from facts without any counts: the rules that read one are the economy's to answer meanwhile.
    Measuring reads the whole town, and a step ends on the save that the next begins with."""
    known = made.known(made.economy, made.catalogue)
    bare = _facts(made.story, made.catalogue, Rest(made.calendar, known), made.calendar)
    return Rest(made.calendar, known, known.measured(bare), bare)


@dataclass(frozen=True)
class _Read:
    """All that a fact is answered from, but for the amounts, which are in `rest` by the side of a mark each is on."""

    catalogue: Catalogue
    story: tuple[object, ...]
    kinds: tuple[Mapping[StateId, type], ...]
    """A condition tells 0 from False, and == doesn't."""
    now: Since
    rest: object


def _kinds(values: Mapping[StateId, Value]) -> Mapping[StateId, type]:
    return {name: type(value) for name, value in values.items()}


def _answer_alike(a: object, b: object) -> bool:
    return isinstance(a, _Read) and isinstance(b, _Read) and a.catalogue is b.catalogue and (a.story, a.kinds, a.now, a.rest) == (b.story, b.kinds, b.now, b.rest)


_FACTS = Same[KeptFacts](8, _answer_alike)
"""A request has some four towns (economy/settling/alike.py), each with and without its counts. By what is read and not by which objects
hold it: the next request reads the same save from the database again."""


def _facts(story: Story, catalogue: Catalogue, rest: Rest, calendar: Calendar) -> KeptFacts:
    """Nobody may change these: a `Working` that is lent them takes its own before it does."""
    now = since(calendar)
    read = _Read(catalogue, tuple(getattr(story, part) for part in READ), (_kinds(story.states), _kinds(story.fixed)), now, rest.read())
    return _FACTS.of(read, lambda: _worked(story, catalogue, rest, now))


def _worked(story: Story, catalogue: Catalogue, rest: Rest, now: Since) -> KeptFacts:
    facts = Working(story, catalogue, rest, now).facts
    facts.uncounted = rest.uncounted
    return facts


def _change(ask: Ask) -> Change:
    return Reopen(ask) if isinstance(ask, str) else ask


def settled(save: Save, catalogue: Catalogue, seam: Seam) -> Save:
    """What a change to the calendar or the economy settles in the story, and the level kept as a stretch opens (EN84). To be
    called after every such change, and once as a save is loaded, before time moves."""
    if (economy := stocked(save.economy, catalogue)) is not save.economy:
        save = replace(save, economy=economy)
    if BeatId("still_turn") in save.story.seen and (grown := StateId("beds_grown")) not in save.story.states:   # it played before it set this (829)
        save = replace(save, story=replace(save.story, states={**save.story.states, grown: True}))
    while True:
        if (economy := brought(save.economy, save.story.states.get(StateId(JARS)))) is not save.economy:
            save = replace(save, economy=economy)
        now = working(save, catalogue, seam)
        story = steps.settle(save.story, catalogue, now.rest, now.now, now.facts).story
        if story is save.story:
            break
        save = replace(save, story=story)
    if handover.due(save, catalogue):
        moved = handover.hand_over(save, catalogue, lambda now: seam.town(now.economy, catalogue, facts_of(now, catalogue, seam)))
        return settled(moved, catalogue, seam)
    save = handover.chosen_late(save, catalogue)
    if MIX_NAMES not in save.story.since:   # before the crews' jobs go, while each mix still has what it was named for
        mixes = mix_names.unnamed(save.economy.mixes, lambda card: {line.text for line in catalogue.lines.get(f"card:{card}", ()) if line.text})
        story = replace(save.story, since={**save.story.since, MIX_NAMES: since(save.calendar)})
        save = replace(save, economy=replace(save.economy, mixes=mixes), story=story)
    if CREWS_JOBS not in save.story.since:
        economy = save.economy
        if crews_mixes.doubtful(catalogue, economy):
            economy = crews_mixes.mended(seam.town(economy, catalogue, facts_of(save, catalogue, seam)))
        story = replace(save.story, since={**save.story.since, CREWS_JOBS: since(save.calendar)})
        save = replace(save, economy=economy, story=story)
    # after the names that an old save was given are taken out, as a mix that the player named stays as it is
    save = handover.names_heirs(save, catalogue, lambda save: seam.town(save.economy, catalogue, now.facts))
    level = seam.known(save.economy, catalogue).arcana()
    return replace(save, economy=arcana.keep_level(save.economy, arcana.COUNTS_FROM in story.opened, level))
