"""Facts over a save: states with a rule are worked out (EN8), and every worked-out answer is kept until a name it read
changes. Nothing kept here is saved."""
from collections.abc import Callable, Mapping
from typing import Protocol

from ..engine.core.ids import CardId
from .conditions import Atom, Cases, Condition, Fact, Name, Value
from .evaluate import first, holds, reads
from .until_change.gated import Gated, HasWhen
from .until_change.same import Stands
from .ids import PersonId, StateId

DAWNED: Name = (Fact.DAYS, "")
"""The change to report when a dawn has passed: every `days:` and `sign:` may differ."""
LOOKED_IN: Name = (Fact.VISITED, "")
"""The change to report when the count of days visited has grown: every `visited:` and `sign:` may differ."""
_SAME = {a: (*group, *also) for group, also in (((Fact.DONE, Fact.STAGE), (Fact.BEGUN,)), ((Fact.PARTY, Fact.SENT), (Fact.BEGUN,)),
                                              ((Fact.BEGUN,), (Fact.DONE, Fact.STAGE)), ((Fact.VISITED, Fact.DAYS, Fact.SIGN), ()))
         for a in group}
"""Kinds the save keeps in one place, so that a change to one is a change to all."""


type _Key = int | Name
"""A condition by its `id`, or the name of a rule's state or a waiting scene."""


class Source(Protocol):
    """What the save itself holds."""

    @property
    def kept(self) -> Mapping[str, Value]:
        """States whose rule has stopped, with the value each keeps (EN9). Report a name added or removed as changed."""
        ...

    def value(self, name: Name) -> Value | frozenset[str]:
        """Any name but a state with a rule or a `waits:`."""
        ...

    def busy(self, person: PersonId) -> CardId | None:
        """As `Facts.busy`."""
        ...


class KeptFacts:
    """The game's `Facts`. Whoever writes to the save says which names changed."""

    def __init__(self, rules: Mapping[str, Cases[Value]], whens: Mapping[str, Condition], source: Source) -> None:
        """`rules` by state id, and each beat's `when` by beat id."""
        self._rules, self._whens, self._source = rules, whens, source
        self._answers: dict[_Key, Value] = {}
        self._reads: dict[_Key, frozenset[Name]] = {}
        """What each of those was read from."""
        self._held: dict[_Key, Condition] = {}
        """The condition that an int key is the `id` of, so that no other can take the id while there is an answer under it."""
        self._shared = False
        """Others read by those three too, so a change is made to copies."""
        self.stands = Stands()
        """Another one after every change. While it is the same, so is every answer."""
        self.uncounted: tuple[KeptFacts, Mapping[StateId, Value]] | None = None
        """The facts of the same save without what the town counts, and those counts, for whoever counts again."""
        self.evaluations = 0
        """How many conditions, rules and waits have been worked out rather than remembered."""

    def value(self, name: Name) -> Value | frozenset[str]:
        known = self._answers.get(name)
        if known is not None:
            return known
        fact, ident = name
        if fact is Fact.STATE:
            if ident in self._source.kept:
                return self._source.kept[ident]
            rule = self._rules.get(ident)
            if rule is not None:
                return self._keep(name, lambda: first(rule, self.holds),
                                  lambda: frozenset(n for case in rule for n in reads(case.when)))
        if fact is Fact.WAITS:
            when, out = self._whens[ident], ((Fact.SEEN, ident), (Fact.DROPPED, ident))
            return self._keep(name, lambda: not any(self._source.value(n) for n in out) and self.holds(when),
                              lambda: reads(when).union(out))
        return self._source.value(name)

    def holds(self, when: Condition) -> bool:
        """Kept under the tree's `id`: hashing a long rule costs more than reading it. An Atom is read anew each time: it is one
        name's value, and callers make them as they go, each of which would be held for as long as these facts are. A `Not` or a
        `Join` comes from the catalogue alone."""
        known = self._answers.get(id(when))   # nearly every call ends here, before the lambdas are made
        if known is not None:
            return bool(known)
        if isinstance(when, Atom):
            return holds(when, self.value)
        self._held[id(when)] = when
        return bool(self._keep(id(when), lambda: holds(when, self.value), lambda: reads(when)))

    def holding[T: HasWhen](self, among: Gated[T]) -> tuple[T, ...]:
        """Those whose `when` holds, in their order."""
        return among.holding.of(self.stands, lambda: tuple(r for r in among.past(self.value) if self.holds(r.when)))

    def _keep(self, key: _Key, work: Callable[[], Value], read: Callable[[], frozenset[Name]]) -> Value:
        if key in self._answers:
            return self._answers[key]
        answer = work()
        self.evaluations += 1
        if key not in self._reads or isinstance(key, int):
            self._reads[key] = read()
        self._answers[key] = answer   # after what it read: another request may be taking a copy (`_as`)
        return answer

    def busy(self, person: PersonId) -> CardId | None:
        return self._source.busy(person)

    def _as(self, other: "KeptFacts") -> None:
        """With all that `other` has worked out, and all that either will until it changes, over a source that stands as its own does."""
        self._answers, self._reads, self._held, self.stands = other._answers, other._reads, other._held, other.stands
        self._shared = other._shared = True

    def supposing(self, told: Mapping[Name, Value | frozenset[str]]) -> "KeptFacts":
        """The same save as it is now, were these so. A state in `told` is that whatever its rule says."""
        return KeptFacts(self._rules, self._whens, _Supposed(self._source, told))

    def changed(self, *names: Name) -> None:
        """Forget every answer read from these, and what was read from those."""
        if names:
            self.stands, self.uncounted = Stands(), None
            if self._shared:
                answers = self._answers.copy()   # before what they read: another request may be adding to them
                self._answers, self._reads, self._held, self._shared = answers, self._reads.copy(), self._held.copy(), False
        for name in names:
            self._answers.pop(name, None)
        kinds = {fact for fact, ident in names if not ident}
        if kinds:
            kinds.add(Fact.SIGN)
        todo = {(same, ident) for fact, ident in names if ident for same in _SAME.get(fact, (fact,))}
        while (todo or kinds) and self._answers:
            gone = [key for key in self._answers if not todo.isdisjoint(read := self._reads[key])
                    or kinds and any(fact in kinds for fact, _ in read)]
            for key in gone:
                del self._answers[key]
            todo, kinds = {key for key in gone if isinstance(key, tuple)}, set[Fact]()


class _Supposed:
    def __init__(self, source: Source, told: Mapping[Name, Value | frozenset[str]]) -> None:
        self._source, self._told = source, told

    @property
    def kept(self) -> Mapping[str, Value]:
        states = {name: value for (fact, name), value in self._told.items() if fact is Fact.STATE and not isinstance(value, frozenset)}
        return {**self._source.kept, **states}

    def value(self, name: Name) -> Value | frozenset[str]:
        return self._told[name] if name in self._told else self._source.value(name)

    def busy(self, person: PersonId) -> CardId | None:
        return self._source.busy(person)
