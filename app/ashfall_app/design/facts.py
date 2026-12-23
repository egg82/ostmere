"""Facts over a save: states with a rule are worked out (EN8), and every worked-out answer is kept until a name it read
changes. Nothing kept here is saved."""
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping
from typing import Protocol

from ..engine.core.ids import CardId
from .conditions import Cases, Condition, Fact, Name, Value
from .evaluate import first, holds, reads
from .ids import PersonId

DAWNED: Name = (Fact.DAYS, "")
"""The change to report when a dawn has passed: every `days:` may differ."""
LOOKED_IN: Name = (Fact.VISITED, "")
"""The change to report when the count of days visited has grown."""
_SAME = {Fact.DONE: Fact.STAGE, Fact.PARTY: Fact.SENT, Fact.VISITED: Fact.DAYS}
"""Kinds the save keeps in one place, so that a change to either is a change to both."""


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
        self._readers = defaultdict[Name, list[_Key]](list)
        self._filed: dict[_Key, Condition | None] = {}
        """Every key that has its readers filed, and the condition an int key is the `id` of, held so it stays that one."""
        self.evaluations = 0
        """How many conditions, rules and waits have been worked out rather than remembered."""

    def value(self, name: Name) -> Value | frozenset[str]:
        fact, ident = name
        if fact is Fact.STATE:
            if ident in self._source.kept:
                return self._source.kept[ident]
            rule = self._rules.get(ident)
            if rule is not None:
                return self._keep(name, lambda: first(rule, self.holds),
                                  lambda: (n for case in rule for n in reads(case.when)))
        if fact is Fact.WAITS:
            when, out = self._whens[ident], ((Fact.SEEN, ident), (Fact.DROPPED, ident))
            return self._keep(name, lambda: not any(self._source.value(n) for n in out) and self.holds(when),
                              lambda: (*out, *reads(when)))
        return self._source.value(name)

    def holds(self, when: Condition) -> bool:
        """Kept under the tree's `id`: hashing a long rule costs more than reading it."""
        known = self._answers.get(id(when))   # nearly every call ends here, before the lambdas are made
        if known is not None:
            return bool(known)
        return bool(self._keep(id(when), lambda: holds(when, self.value), lambda: reads(when), when))

    def _keep(self, key: _Key, work: Callable[[], Value], read: Callable[[], Iterable[Name]],
              when: Condition | None = None) -> Value:
        if key in self._answers:
            return self._answers[key]
        answer = self._answers[key] = work()
        self.evaluations += 1
        if key not in self._filed:
            self._filed[key] = when
            for name in {filed for n in read() for filed in _filed_under(n)}:
                self._readers[name].append(key)
        return answer

    def busy(self, person: PersonId) -> CardId | None:
        return self._source.busy(person)

    def supposing(self, told: Mapping[Name, Value | frozenset[str]]) -> "KeptFacts":
        """The same save as it is now, were these so. A state in `told` is that whatever its rule says."""
        return KeptFacts(self._rules, self._whens, _Supposed(self._source, told))

    def changed(self, *names: Name) -> None:
        """Forget every answer read from these, and what was read from those."""
        todo = [(_SAME.get(fact, fact), ident) if ident else (fact, ident) for fact, ident in names]
        for name in todo:
            self._answers.pop(name, None)
        while todo:
            for key in self._readers.get(todo.pop(), ()):
                if key in self._answers:
                    del self._answers[key]
                    if isinstance(key, tuple):
                        todo.append(key)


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


def _filed_under(name: Name) -> tuple[Name, ...]:
    fact, ident = name
    own = (_SAME.get(fact, fact), ident)
    return (own, (fact, "")) if fact in (Fact.DAYS, Fact.VISITED) else (own,)
