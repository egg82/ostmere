"""The facts while the economy moves. A condition may read a state the game counts for itself, and that can change between one
instant and the next, so those states, and the rules that read them, are answered from here and all else from the save."""
from collections.abc import Mapping
from functools import lru_cache

from ..design.conditions import Cases, Fact, Facts, Name, Value
from ..design.evaluate import reads
from ..design.facts import KeptFacts
from ..design.ids import PersonId, StateId
from ..engine.core.ids import CardId
from .plan import Plan


@lru_cache(maxsize=8)
def _moving(plan: "_Kept") -> Mapping[str, Cases[Value]]:
    """The rules that read a measured state, themselves or through another rule."""
    rules = {s.id: s.rule for s in plan.plan.catalogue.states.values() if s.rule is not None}
    of = {name: {n for fact, n in (r for case in rule for r in reads(case.when)) if fact is Fact.STATE} for name, rule in rules.items()}
    moved: set[str] = {str(s) for s in plan.plan.measured}
    while more := {name for name, read in of.items() if name not in moved and read & moved}:
        moved |= more
    return {name: rule for name, rule in rules.items() if name in moved}


class _Kept:
    def __init__(self, plan: Plan) -> None:
        self.plan = plan

    def __hash__(self) -> int:
        return id(self.plan)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _Kept) and other.plan is self.plan


class _Under:
    """What the save says, but for the measured states."""

    def __init__(self, facts: Facts, counts: dict[StateId, Value]) -> None:
        self.facts, self.counts = facts, counts
        self.kept: dict[str, Value] = {}

    def value(self, name: Name) -> Value | frozenset[str]:
        fact, ident = name
        if fact is Fact.STATE and ident in self.counts:
            return self.counts[StateId(ident)]
        return self.facts.value(name)

    def busy(self, person: PersonId) -> CardId | None:
        return self.facts.busy(person)


class LiveFacts(KeptFacts):
    def __init__(self, plan: Plan, facts: Facts) -> None:
        states = plan.catalogue.states
        rules = {name: rule for name, rule in _moving(_Kept(plan)).items()
                 if (fixed := states[StateId(name)].fixed) is None or not facts.holds(fixed)}
        self.counts: dict[StateId, Value] = {}
        super().__init__(rules, {b.id: b.when for b in plan.catalogue.beats.values()}, _Under(facts, self.counts))

    def count(self, counts: Mapping[StateId, Value]) -> frozenset[Name]:
        """Take these values. The names that came out different."""
        moved = {s: v for s, v in counts.items() if s not in self.counts or self.counts[s] != v}
        self.counts.update(moved)
        names = frozenset((Fact.STATE, str(s)) for s in moved)
        self.changed(*names)
        return names
