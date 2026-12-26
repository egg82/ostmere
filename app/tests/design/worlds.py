"""Seeded random saves, held in the reader's `Run`, so that both evaluators read one and the same world."""
import random
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field

import sheet_conditions as reader
from sheet_model import Run, Value

from ashfall_app.design.conditions import Fact, Name
from ashfall_app.design.conditions import Value as GameValue
from ashfall_app.design.ids import PersonId, StateId
from ashfall_app.design.records import StateKind
from ashfall_app.engine.core.ids import CardId
from tests.design.design_sheets import Design

NOW = 1000
NOBODY = "nobody"
type Key = tuple[str, str]
"""A raw name: the part of the run, and the name there."""
PARTS = {Fact.DONE: "stage", Fact.PARTY: "sent", Fact.SIGN: "days"}


class OfRun:
    """The reader's run as the game's `Source`."""

    def __init__(self, run: Run) -> None:
        self.run = run
        self.kept: dict[str, GameValue] = {}

    def value(self, name: Name) -> GameValue | frozenset[str]:
        if name[0] is Fact.DROPPED:
            return False  # the reader drops no scene
        got = self.run.value(name[0].value, name[1])
        return frozenset(got) if isinstance(got, list) else got

    def busy(self, person: PersonId) -> CardId | None:
        return next((CardId(card) for card, party in self.run.sent.items() if person in party), None)


@dataclass
class Domain:
    """What each raw name may be, from each state's declared kind and the numbers and people conditions compare with."""

    design: Design
    top: dict[Key, int] = field(default_factory=dict[Key, int])
    people: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    visits: int = 0
    """One more than the most days visited any condition asks for."""
    known: dict[Key, list[Value]] = field(default_factory=dict[Key, list[Value]])

    @classmethod
    def of(cls, design: Design) -> "Domain":
        out, people = cls(design), defaultdict[str, set[str]](set)
        for text in design.conditions:
            for atom in reader.atoms(reader.parse(text)):
                key = (raw(Fact(atom.kind)), atom.name)
                if atom.val is not None and atom.val.isdigit():
                    out.top[key] = max(out.top.get(key, 0), int(atom.val))
                elif atom.kind == "sent" and atom.val is not None:
                    people[atom.name].add(atom.val)
        out.people = {card: sorted(found) for card, found in people.items()}
        out.visits = max(n for (kind, _), n in out.top.items() if kind == "visited") + 1
        return out

    def values(self, key: Key) -> list[Value]:
        if key not in self.known:
            self.known[key] = self._values(*key)
        return self.known[key]

    def _values(self, kind: str, name: str) -> list[Value]:
        top = self.top.get((kind, name), 0)
        if kind == "state":
            state = self.design.states[StateId(name)]
            if state.kind is StateKind.COUNT:
                return list(range(top + 2))
            return [None, True, False] if state.kind is StateKind.FLAG else [None, *state.values]
        if kind == "stage":
            return list(range(max(top, self.design.reader.full.get(name, 0)) + 2))
        if kind in ("days", "visited"):
            return [None, *range(top + 2)]
        if kind == "sent":
            return self._parties(name)
        assert kind in ("seen", "open"), kind
        return [False, True]

    def _parties(self, card: str) -> list[Value]:
        """Every choice of the people conditions name, made up to each size with people they don't."""
        named = [list[str]()]
        for person in self.people.get(card, []):
            named += [[*party, person] for party in named]
        size = self.top.get(("sent", card), 0) + 1
        return [party + [f"{NOBODY}{n}" for n in range(more)] for party in named for more in range(size + 1)]


def raw(fact: Fact) -> str:
    """The part of the run a kind of fact is drawn under."""
    return PARTS.get(fact, fact.value)


def _keys(fact: Fact, name: str) -> list[Key]:
    """What a name is drawn from: `begun:` from both the stages built and who has left."""
    if fact in (Fact.DAYS, Fact.VISITED, Fact.SIGN):
        return [("days", name), ("visited", name)]
    return [("stage", name), ("sent", name)] if fact is Fact.BEGUN else [(raw(fact), name)]


def make_run(domain: Domain, rng: random.Random, names: Iterable[Name], limits: dict[Key, list[Value]] | None = None) -> Run:
    """A run with each raw name among `names` drawn from its domain, or from its `limits` where it has them."""
    limits, built = limits or {}, domain.design
    drawn: dict[Key, Value] = {}
    for fact, name in sorted(names, key=lambda n: (n[0].value, n[1])):
        if fact is not Fact.WAITS and not (fact is Fact.STATE and name in built.rules):
            for key in _keys(fact, name):
                if key not in drawn:
                    drawn[key] = rng.choice(limits.get(key) or domain.values(key))
    parts: defaultdict[str, dict[str, Value]] = defaultdict(dict)
    for (kind, name), got in drawn.items():
        parts[kind][name] = got
    at: dict[str, tuple[float, int]] = {n: (NOW - d, domain.visits - int(str(parts["visited"][n] or 0)))
                                        for n, d in parts["days"].items() if isinstance(d, int)}
    stages = {n: v for n, v in parts["stage"].items() if isinstance(v, int)}
    sent = {n: v for n, v in parts["sent"].items() if isinstance(v, list)}
    base = built.reader
    return Run(states=parts["state"], rules=base.rules, whens=base.whens, full=base.full, stages=stages,
               sent=sent, asked={n: NOW for n, v in parts["open"].items() if v},
               seen=[n for n, v in parts["seen"].items() if v], at=at, day=NOW,
               visited=[*range(domain.visits - 1), NOW - rng.choice((1, 2, 3, 5, 40))])   # the last look is what `sign:` counts by
