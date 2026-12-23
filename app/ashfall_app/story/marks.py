"""What a finished card sets and pays, read as things stood when that party went (EN40)."""
from collections.abc import Mapping
from dataclasses import dataclass

from ..design.cards import Card, Sets
from ..design.catalogue import Catalogue
from ..design.conditions import Fact, Facts, Name, Value
from ..design.effects import CardTarget, Effect, Per
from ..design.facts import KeptFacts
from ..design.ids import PersonId, StateId
from ..design.sets import applied
from ..engine.core.ids import CardId
from .state import Finish

type Went = Mapping[Name, Value | frozenset[str]]
"""Who went and what was set as they left, by the name that asks for it. economy/cards.py's `went` gives it."""


@dataclass(frozen=True)
class Done:
    sets: tuple[Sets, ...]
    """The outcome's, then those of each mark that held, in order."""
    pays: tuple[Effect, ...]
    last: bool
    """The card is finished with this stage, as an unlimited card is each time."""


class _Then:
    """The save as it is, under what the party left with, under what the marks before have set."""

    def __init__(self, facts: Facts, went: Went, kept: Mapping[str, Value]) -> None:
        self.facts, self.over, self.kept = facts, dict(went), kept

    def value(self, name: Name) -> Value | frozenset[str]:
        return self.over[name] if name in self.over else self.facts.value(name)

    def busy(self, person: PersonId) -> CardId | None:
        return self.facts.busy(person)


def done(card: Card, finish: Finish, catalogue: Catalogue, facts: Facts, went: Went) -> Done:
    """A mark's own set is seen by the marks after it and by the pays, over what the party left with."""
    fixed = {str(s.id): facts.value((Fact.STATE, s.id)) for s in catalogue.states.values() if s.fixed and facts.holds(s.fixed)}
    then = _Then(facts, went, {name: value for name, value in fixed.items() if not isinstance(value, frozenset)})
    reads = KeptFacts({str(s.id): s.rule for s in catalogue.states.values() if s.rule is not None},
                      {b.id: b.when for b in catalogue.beats.values()}, then)
    out = list[Sets]()

    def put(sets: Sets) -> None:
        def now(state: StateId) -> Value:
            value = reads.value((Fact.STATE, state))
            assert not isinstance(value, frozenset)
            return value
        new = {(Fact.STATE, str(state)): value for state, value in applied(sets, now).items()}
        then.over |= new
        reads.changed(*new)
        out.append(sets)

    last = card.stages is None or finish.stage >= card.stages
    for outcome in card.outcomes:
        if outcome.id == finish.outcome:
            put(outcome.sets)
    for mark in card.marks if last else ():
        if reads.holds(mark.when):
            put(mark.sets)
    pays = tuple(e for e, stage in card.pays if _falls_due(card, e, stage, finish.stage, last) and reads.holds(e.when))
    return Done(tuple(out), pays, last)


def _falls_due(card: Card, effect: Effect, stage: int | None, at: int, last: bool) -> bool:
    """What is paid for each of the card's own stages comes with every one, and all else at the stage named or the last."""
    if stage is not None:
        return stage == at
    return last or effect.per is Per.EACH and CardTarget(card.id) in effect.each
