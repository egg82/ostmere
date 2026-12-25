"""What the story's own share of the save answers, and the one way the story changes: every change is reported and followed by
what it settles for good, before the next one."""
from collections.abc import Iterable, Mapping
from dataclasses import replace
from typing import Protocol

from ..design.cards import Sets
from ..design.catalogue import Catalogue
from ..design.conditions import Fact, Name, Value
from ..design.facts import KeptFacts
from ..design.ids import BeatId, PersonId, StateId, StretchId
from ..design.records import Clear, Question
from ..design.saying.sums import Numbers, no_numbers
from ..design.sets import applied
from ..design.parts.worked_out import counted
from ..engine.core.ids import CardId, OfferId
from .dropping import still_dropped, waiting
from .fixed import fix
from .state import Since, Story


SEASON = StateId("season")
READ = ("states", "fixed", "seen", "opened", "asked", "dropped", "since", "stages", "season")
"""The parts of a story that a fact is read from. Two stories with the same ones answer every fact alike."""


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
        if fact is Fact.SET:
            return self._put(StateId(ident))
        if fact is Fact.SEEN:
            return ident in self.story.seen
        if fact is Fact.OPENED:
            return ident in self.story.opened
        if fact is Fact.OPEN:
            return ident in self.story.asked
        if fact is Fact.DROPPED:
            return ident in self.story.dropped
        if fact in (Fact.DAYS, Fact.VISITED):
            return self._since(fact, ident)
        if fact is Fact.SIGN:
            return self._sign(BeatId(ident))
        return self._rest.value(name)

    def _state(self, name: StateId) -> Value | frozenset[str]:
        state = self._catalogue.states.get(name)
        if state is not None and counted(state) and (count := self._rest.value((Fact.STATE, name))) is not None:
            return count
        if name in self.story.states or state is not None and not counted(state):
            return self._put(name)
        return self._rest.value((Fact.STATE, name))

    def _put(self, name: StateId) -> Value:
        """As the story or the player left it, whatever the game counts."""
        state = self._catalogue.states.get(name)
        return self.story.states[name] if name in self.story.states else state.start if state else None

    def _since(self, fact: Fact, ident: str) -> int | None:
        then = self.story.seen.get(BeatId(ident)) or self.story.since.get(ident) or self.story.stages.get(ident)
        if then is None:
            return None
        return self._now.dawn - then.dawn if fact is Fact.DAYS else self._now.visited - then.visited

    def _sign(self, scene: BeatId) -> int | None:
        then = self.story.seen.get(scene)
        return None if then is None else min(self._now.dawn, self.story.season.looked_in + 1) - then.dawn


class _NothingOpen:
    """The same save with no question on screen. Another question opening never takes one off, so a question that is asked reads
    `open:` as no, in a state's rule as well (EN27)."""

    def __init__(self, source: StorySource) -> None:
        self._source = source

    @property
    def kept(self) -> Mapping[str, Value]:
        return self._source.kept

    def value(self, name: Name) -> Value | frozenset[str]:
        return False if name[0] is Fact.OPEN else self._source.value(name)

    def busy(self, person: PersonId) -> CardId | None:
        return self._source.busy(person)


class Working:
    """A story as one step changes it. `facts` always reads it as it is now, and `changed` has every name that differs."""

    def __init__(self, story: Story, catalogue: Catalogue, rest: Rest, now: Since, numbers: Numbers = no_numbers,
                 facts: KeptFacts | None = None) -> None:
        """`numbers` is what a line's blanks may ask of the rest of the game. Only a step that says something needs it. `facts` answer for
        this very story, are somebody else's too, and are left to them as soon as the story changes."""
        self.catalogue, self.now, self.rest, self.numbers = catalogue, now, rest, numbers
        self._source = StorySource(story, catalogue, now, rest)
        self._lent = facts is not None
        self.facts = facts or KeptFacts(catalogue.rules, catalogue.whens, self._source)
        self._unopened = KeptFacts(catalogue.rules, catalogue.whens, _NothingOpen(self._source))
        self.changed = frozenset[Name]()

    @property
    def story(self) -> Story:
        return self._source.story

    def copy(self) -> "Working":
        """To change with this one left as it is."""
        out = Working(self.story, self.catalogue, self.rest, self.now, self.numbers)
        out.changed = self.changed
        return out

    def change(self, story: Story, names: Iterable[Name] = ()) -> None:
        self._turn_to(story, frozenset(names))
        self.settle()

    def settle(self) -> None:
        """Rules that stop, stretches that open or end, scenes dropped or waiting again (ruling 340), and questions that go
        unanswered (EN27), until nothing more does."""
        while True:
            story, names = fix(self.story, self.catalogue.states, self.facts)
            stretches = self.catalogue.stretches
            shut = story.opened | self.catalogue.beyond
            opened = story.opened | {s.id for s in stretches if s.id not in shut and self.facts.holds(s.opens)}
            ended = story.ended | {s.id for s in stretches if s.id in story.opened - story.ended and self.facts.holds(s.ends)}
            names |= {(Fact.OPENED, str(s)) for s in opened - story.opened}
            dropped = still_dropped(self.catalogue, self.facts, story.dropped)
            names |= {(Fact.DROPPED, str(b)) for b in story.dropped - dropped}
            if (opened, ended) != (story.opened, story.ended) or names:
                self._turn_to(replace(story, opened=opened, ended=ended, dropped=dropped), names)
                self._drop(opened - story.opened)
                continue
            gone = [q for q, asked in story.asked.items() if not self.stands(self.catalogue.questions[q], asked.again)]
            if not gone:
                return
            self._turn_to(replace(story, asked={q: a for q, a in story.asked.items() if q not in gone}),
                          frozenset((Fact.OPEN, q) for q in gone))

    def _drop(self, opening: frozenset[StretchId]) -> None:
        """What waits as those stretches open, read with them already open."""
        if found := waiting(self.catalogue, self.facts, self.story, opening):
            self._turn_to(replace(self.story, dropped=self.story.dropped | found),
                          frozenset((Fact.DROPPED, str(b)) for b in found))

    def undrop(self, beat: BeatId) -> None:
        """A scene that is playing wasn't waiting."""
        if beat in self.story.dropped:
            self._turn_to(replace(self.story, dropped=self.story.dropped - {beat}), frozenset({(Fact.DROPPED, str(beat))}))

    def settled(self, question: Question) -> bool:
        """Answered or left, or a scene or another question has settled it by setting its state."""
        return question.id in self.story.answered or self.facts.value((Fact.STATE, question.id)) is not None

    def stands(self, question: Question, again: bool) -> bool:
        """Whether it stays on screen, asked for the first time or `again`."""
        when = question.again if again else question.when
        return when is not None and (again or not self.settled(question)) and self._unopened.holds(when)

    def put(self, sets: Sets, story: Story | None = None, names: Iterable[Name] = ()) -> None:
        """`story` and `names` are what else changes at the same moment."""
        if sets or story is not None:
            new, story = applied(sets, self._now_is), story or self.story
            if new.get(SEASON, now := self._now_is(SEASON)) != now:
                story = replace(story, season=replace(story.season, turned=self.now, turns=story.season.turns + 1))
            self.change(replace(story, states={**story.states, **new}), (*names, *((Fact.STATE, name) for name in new)))

    def keep(self, names: Iterable[StateId]) -> None:
        """Those states stay for good as they are now, as if a rule of theirs had stopped (EN9)."""
        new = {name: self._now_is(name) for name in names if name not in self.story.fixed}
        if new:
            self.change(replace(self.story, fixed={**self.story.fixed, **new}), ((Fact.STATE, name) for name in new))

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
        if self._lent:
            self.facts, self._lent = KeptFacts(self.catalogue.rules, self.catalogue.whens, self._source), False
        self.facts.changed(*names)
        self._unopened.changed(*names)
        self.changed |= names


def _of_beat(beat: BeatId) -> tuple[Name, ...]:
    return (Fact.SEEN, beat), (Fact.DAYS, beat)
