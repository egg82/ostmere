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
    """The rules that read a measured state, who is out on a card or whether it has begun, themselves or through another rule."""
    rules = plan.plan.catalogue.rules
    of = {name: {n for fact, n in (r for case in rule for r in reads(case.when)) if fact is Fact.STATE} for name, rule in rules.items()}
    moved: set[str] = {str(s) for s in plan.plan.measured}
    moved |= {name for name, rule in rules.items() if any(fact in (Fact.BEGUN, Fact.SENT, Fact.PARTY) for case in rule for fact, _ in reads(case.when))}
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
        self.gone: dict[Name, frozenset[str] | int] = {}
        self.kept: dict[str, Value] = {}

    def value(self, name: Name) -> Value | frozenset[str]:
        fact, ident = name
        if fact is Fact.STATE and ident in self.counts:
            return self.counts[StateId(ident)]
        if name in self.gone:
            return self.gone[name]
        return self.facts.value(name)

    def busy(self, person: PersonId) -> CardId | None:
        return self.facts.busy(person)


class LiveFacts(KeptFacts):
    def __init__(self, plan: Plan, facts: Facts) -> None:
        states = plan.catalogue.states
        rules = {name: rule for name, rule in _moving(_Kept(plan)).items()
                 if (fixed := states[StateId(name)].fixed) is None or not facts.holds(fixed)}
        self.counts: dict[StateId, Value] = {}
        self.under = _Under(facts, self.counts)
        super().__init__(rules, {b.id: b.when for b in plan.catalogue.beats.values()}, self.under)

    def copy(self) -> "LiveFacts":
        """To change with this one left as it is."""
        out = LiveFacts.__new__(LiveFacts)
        out.counts = dict(self.counts)
        out.under = _Under(self.under.facts, out.counts)
        out.under.gone = dict(self.under.gone)
        KeptFacts.__init__(out, self._rules, self._whens, out.under)
        out._as(self)
        return out

    def gone(self, card: CardId, people: tuple[PersonId, ...]) -> tuple[Name, ...]:
        """A party has left. The names that this changes."""
        told: dict[Name, frozenset[str] | int] = {(Fact.SENT, card): frozenset(str(p) for p in people), (Fact.PARTY, card): len(people)}
        self.under.gone.update(told)
        self.changed(*told)
        return tuple(told)

    def began(self, cards: tuple[CardId, ...]) -> tuple[Name, ...]:
        """These jobs' first stages have started. The names that this changes."""
        told: dict[Name, int] = {(Fact.BEGUN, card): True for card in cards}
        self.under.gone.update(told)
        self.changed(*told)
        return tuple(told)

    def stood(self, cards: tuple[CardId, ...]) -> tuple[Name, ...]:
        """These standing cards have their first hands. The names that this changes."""
        told: dict[Name, int] = {(Fact.STAGE, card): 1 for card in cards}
        self.under.gone.update({**told, **{(Fact.BEGUN, card): True for card in cards}})
        self.changed(*told, *((Fact.BEGUN, card) for card in cards))
        return tuple(told)

    def count(self, counts: Mapping[StateId, Value]) -> frozenset[Name]:
        """Take these values. The names that read different now, from before the first count too."""
        names = frozenset((Fact.STATE, str(s)) for s, v in counts.items() if _differ(self.under.value((Fact.STATE, str(s))), v))
        self.counts.update(counts)
        self.changed(*names)
        return names


def _differ(was: object, now: object) -> bool:
    """A condition tells 0 from False."""
    return was != now or type(was) is not type(now)
