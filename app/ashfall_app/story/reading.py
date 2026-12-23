"""What the story's own share of the save answers, and the one way the story changes: every change is reported and followed by
what it settles for good, before the next one."""
from collections.abc import Iterable, Mapping
from dataclasses import replace
from typing import Protocol

from ..design.cards import Sets
from ..design.catalogue import Catalogue
from ..design.conditions import Fact, Name, Value
from ..design.facts import KeptFacts
from ..design.ids import BeatId, PersonId, StateId
from ..design.records import Clear
from ..design.sets import applied
from ..engine.core.ids import CardId, OfferId
from .fixed import fix
from .state import Since, Story


class Rest(Protocol):
    """Everything the story doesn't hold: the calendar's words, cards, parties and what the economy measures. A `Facts` is one."""

    def value(self, name: Name) -> Value | frozenset[str]: ...

    def busy(self, person: PersonId) -> CardId | None: ...


class StorySource:
    """design/facts.py's `Source` over a story."""

    def __init__(self, story: Story, catalogue: Catalogue, now: Since, rest: Rest) -> None:
        self._catalogue, self._now, self._rest = catalogue, now, rest
        self.turn_to(story)

    def turn_to(self, story: Story) -> None:
        self.story = story
        self.kept: Mapping[str, Value] = {str(name): value for name, value in story.fixed.items()}

    def busy(self, person: PersonId) -> CardId | None:
        return self._rest.busy(person)

    def value(self, name: Name) -> Value | frozenset[str]:
        fact, ident = name
        if fact is Fact.STATE:
            return self._state(StateId(ident))
        if fact is Fact.SEEN:
            return ident in self.story.seen
        if fact is Fact.OPENED:
            return ident in self.story.opened
        if fact is Fact.OPEN:
            return ident in self.story.asked
        if fact in (Fact.DAYS, Fact.VISITED):
            return self._since(fact, ident)
        return self._rest.value(name)

    def _state(self, name: StateId) -> Value | frozenset[str]:
        state = self._catalogue.states.get(name)
        if state is not None and state.measured and (count := self._rest.value((Fact.STATE, name))) is not None:
            return count
        if name in self.story.states:
            return self.story.states[name]
        return self._rest.value((Fact.STATE, name)) if state is None or state.measured else state.start

    def _since(self, fact: Fact, ident: str) -> int | None:
        then = self.story.seen.get(BeatId(ident)) or self.story.since.get(ident)
        if then is None:
            return None
        return self._now.dawn - then.dawn if fact is Fact.DAYS else self._now.visited - then.visited


class Working:
    """A story as one step changes it. `facts` always reads it as it is now, and `changed` has every name that differs."""

    def __init__(self, story: Story, catalogue: Catalogue, rest: Rest, now: Since) -> None:
        self.catalogue, self.now, self.rest = catalogue, now, rest
        self._source = StorySource(story, catalogue, now, rest)
        self.facts = KeptFacts(catalogue.rules, catalogue.whens, self._source)
        self.changed = frozenset[Name]()

    @property
    def story(self) -> Story:
        return self._source.story

    def copy(self) -> "Working":
        """To change with this one left as it is."""
        out = Working(self.story, self.catalogue, self.rest, self.now)
        out.changed = self.changed
        return out

    def change(self, story: Story, names: Iterable[Name] = ()) -> None:
        self._turn_to(story, frozenset(names))
        self.settle()

    def settle(self) -> None:
        """Rules that stop and stretches that open or end, until nothing more does."""
        while True:
            story, names = fix(self.story, self.catalogue.states, self.facts)
            stretches = self.catalogue.stretches
            opened = story.opened | {s.id for s in stretches if s.id not in story.opened and self.facts.holds(s.opens)}
            ended = story.ended | {s.id for s in stretches if s.id in story.opened - story.ended and self.facts.holds(s.ends)}
            names |= {(Fact.OPENED, str(s)) for s in opened - story.opened}
            if (opened, ended) == (story.opened, story.ended) and not names:
                return
            self._turn_to(replace(story, opened=opened, ended=ended), names)

    def put(self, sets: Sets) -> None:
        if sets:
            new = applied(sets, self._now_is)
            self.change(replace(self.story, states={**self.story.states, **new}), ((Fact.STATE, name) for name in new))

    def play(self, beat: BeatId, stamp: bool) -> None:
        """The scene counts as seen, from today if `stamp`."""
        if stamp:
            self.change(replace(self.story, seen={**self.story.seen, beat: self.now}), _of_beat(beat))

    def clear(self, clear: Clear) -> None:
        """Those states are as they were before anything set or fixed them, and the scene has played today."""
        gone, story = frozenset(clear.states), self.story
        self.change(replace(
            story, states={k: v for k, v in story.states.items() if k not in gone},
            fixed={k: v for k, v in story.fixed.items() if k not in gone},
            answered={k: v for k, v in story.answered.items() if StateId(k) not in gone},
            asked={k: v for k, v in story.asked.items() if StateId(k) not in gone}, seen={**story.seen, clear.scene: self.now},
        ), (*((Fact.STATE, name) for name in gone), *((Fact.OPEN, OfferId(name)) for name in gone), *_of_beat(clear.scene)))

    def _now_is(self, name: StateId) -> Value:
        value = self.facts.value((Fact.STATE, name))
        assert not isinstance(value, frozenset)
        return value

    def _turn_to(self, story: Story, names: frozenset[Name]) -> None:
        self._source.turn_to(story)
        self.facts.changed(*names)
        self.changed |= names


def _of_beat(beat: BeatId) -> tuple[Name, ...]:
    return (Fact.SEEN, beat), (Fact.DAYS, beat)
