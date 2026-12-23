"""Finds a save in which conditions hold. A goal is narrowed, atom by atom, to the values each stored fact may have; a choice between ways
to meet it is put off until nothing else is left, then the fewest ways first. Nothing found within `TRIES` choices is None, which is
not a proof that there is none."""
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, field

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Condition, Fact, Join, Name, Not, Op, Value
from ashfall_app.design.evaluate import holds
from ashfall_app.design.ids import StateId
from ashfall_app.design.records import StateKind
from ashfall_app.engine.core.ids import CardId, OfferId

TRIES = 4_000
type Var = Name
type Domain = frozenset[Value]
type Test = Callable[[Value], bool]


@dataclass(frozen=True)
class Is:
    """A state, raw or worked out, has a value that passes."""

    state: str
    test: Test


@dataclass(frozen=True)
class Goal:
    when: Condition
    want: bool = True


@dataclass(frozen=True)
class Either:
    """One of these ways, each a list of goals that must all be met."""

    ways: tuple[tuple["Wanted", ...], ...]


type Wanted = Goal | Is | Either


@dataclass
class Solver:
    made: Catalogue
    top: dict[Name, int] = field(default_factory=dict[Name, int])
    """The most any condition compares a count with."""
    left: int = 0

    def __post_init__(self) -> None:
        for when in self._conditions():
            for atom in _atoms(when):
                if str(atom.against).isdigit():
                    key = (atom.fact, atom.name)
                    self.top[key] = max(self.top.get(key, 0), int(str(atom.against)))

    def _conditions(self) -> Iterator[Condition]:
        made = self.made
        for q in made.questions.values():
            yield from (q.when, q.until, *(a.when for a in (*q.answers, *q.changes)), *((q.again,) if q.again else ()))
        yield from (case.when for s in made.states.values() for case in s.rule or ())
        yield from (b.when for b in made.beats.values())

    def saves(self, goals: Iterable[Wanted]) -> Iterator[Mapping[Var, Domain]]:
        """What each stored fact may be, for one way after another."""
        self.left = TRIES
        yield from self._meet(tuple(goals), {})

    def _meet(self, goals: tuple[Wanted, ...], held: dict[Var, Domain]) -> Iterator[Mapping[Var, Domain]]:
        held, put_off = dict(held), list[Either]()
        todo = list(goals)
        while todo:
            goal = todo.pop()
            if isinstance(goal, Either):
                put_off.append(goal)
                continue
            found = self._step(goal, held)
            if found is None:
                return
            todo += found
        open_ways = list[tuple[tuple[Wanted, ...], ...]]()
        for choice in put_off:
            ways = tuple(w for w in choice.ways if not self._clashes(w, held))
            if not ways:
                return
            open_ways.append(ways)
        if not open_ways:
            yield held
            return
        open_ways.sort(key=len)
        first, rest = open_ways[0], tuple(Either(w) for w in open_ways[1:])
        for way in first:
            self.left -= 1
            if self.left < 0:
                return
            yield from self._meet((*way, *rest), held)

    def _clashes(self, way: tuple[Wanted, ...], held: Mapping[Var, Domain]) -> bool:
        """Whether one of its own atoms already can't be."""
        now = dict(held)
        return any(not isinstance(goal, Either) and self._step(goal, now) is None for goal in way)

    def _step(self, goal: Goal | Is, held: dict[Var, Domain]) -> list[Wanted] | None:
        """Narrows `held` and gives the goals that are left of this one, or None if it can't be met."""
        if isinstance(goal, Is):
            return self._state(goal.state, goal.test, held)
        when, want = goal.when, goal.want
        if isinstance(when, Not):
            return [Goal(when.part, not want)]
        if isinstance(when, Join):
            parts = tuple(Goal(p, want) for p in when.parts)
            return list(parts) if when.every == want else [Either(tuple((p,) for p in parts))]
        return self._atom(when, want, held)

    def _atom(self, atom: Atom, want: bool, held: dict[Var, Domain]) -> list[Wanted] | None:
        def test(value: Value) -> bool:
            got = holds(Atom(atom.fact, atom.name, atom.op, atom.against), lambda _: value)
            return got == want
        fact, name = atom.fact, atom.name
        if fact is Fact.STATE:
            return self._state(name, test, held)
        if fact is Fact.WAITS:
            both = (Goal(Atom(Fact.SEEN, name), False), Goal(self.made.whens[name]))
            return list[Wanted](both) if want else [Either(tuple((Goal(g.when, not g.want),) for g in both))]
        if fact is Fact.DONE:
            stages = self.made.cards[CardId(name)].stages
            if stages is None:
                return self._narrow((fact, name), test, held)
            return self._narrow((Fact.STAGE, name), lambda v: (isinstance(v, int) and v >= stages) == want, held)
        if fact is Fact.SENT:
            if atom.op is Op.TRUE:
                return self._narrow((Fact.PARTY, name), lambda v: bool(v) == want, held)
            goes = (atom.op is Op.IS) == want
            if self._narrow((fact, f"{name}={atom.against}"), lambda v: v is goes, held) is None:
                return None
            return self._narrow((Fact.PARTY, name), lambda v: bool(v), held) if goes else []
        if fact is Fact.OPEN and want:
            if self._narrow((fact, name), test, held) is None:
                return None
            return [Goal(self.made.questions[OfferId(name)].when), Is(name, lambda v: v is None)]
        if fact in (Fact.DAYS, Fact.VISITED, Fact.SEEN):
            return self._happened(fact, name, test, held)
        return self._narrow((fact, name), test, held)

    def _happened(self, fact: Fact, name: str, test: Test, held: dict[Var, Domain]) -> list[Wanted] | None:
        """That it has, how many days ago and how many visits go together."""
        got = self._narrow((fact, name), test, held)
        if got is None:
            return None
        now = held[(fact, name)]
        never, ever = all(_no(v) for v in now), not any(_no(v) for v in now)
        for other in (Fact.SEEN, Fact.DAYS, Fact.VISITED):
            if other is fact or not (never or ever) or other is Fact.SEEN and name not in self.made.beats:
                continue
            if self._narrow((other, name), lambda v: _no(v) == never, held) is None:
                return None
        return []

    def _state(self, name: str, test: Test, held: dict[Var, Domain]) -> list[Wanted] | None:
        rule = self.made.rules.get(name)
        if rule is None:
            return self._narrow((Fact.STATE, name), test, held)
        ways: list[tuple[Wanted, ...]] = [(*(Goal(c.when, False) for c in rule[:n]), Goal(case.when))
                                          for n, case in enumerate(rule) if test(case.value)]
        if test(None):
            ways.append(tuple(Goal(c.when, False) for c in rule))
        return [Either(tuple(ways))] if len(ways) != 1 else list[Wanted](ways[0])

    def _narrow(self, var: Var, test: Test, held: dict[Var, Domain]) -> list[Wanted] | None:
        now = held[var] if var in held else self.domain(var)
        kept = frozenset(v for v in now if test(v))
        if not kept:
            return None
        held[var] = kept
        return []

    def domain(self, var: Var) -> Domain:
        fact, name = var
        top = self.top.get(var, 0) + 2
        if fact is Fact.STATE:
            state = self.made.states.get(StateId(name))
            if state is None or state.kind is StateKind.COUNT:
                return frozenset({state.start if state else None, *range(top)})
            return frozenset({state.start, None, True, False} if state.kind is StateKind.FLAG else {state.start, None, *state.values})
        if fact in (Fact.DAYS, Fact.VISITED):
            return frozenset({None, *range(top)})
        if fact is Fact.PARTY:
            return frozenset(range(max(top, 4)))
        if fact is Fact.STAGE:
            return frozenset(range(max(top, (self.made.cards[CardId(name)].stages or 0) + 1)))
        return frozenset({False, True})


def _no(value: Value) -> bool:
    """It hasn't happened. A 0 is that it has, today."""
    return value is None or value is False


def _atoms(when: Condition) -> Iterator[Atom]:
    if isinstance(when, Atom):
        yield when
    elif isinstance(when, Not):
        yield from _atoms(when.part)
    else:
        for part in when.parts:
            yield from _atoms(part)
