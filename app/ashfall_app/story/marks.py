"""What a finished card sets and pays, read as things stood when that party went (EN40)."""
from collections.abc import Mapping

from ..design.cards import Card, Sets
from ..design.conditions import Condition, Fact, Name, Value
from ..design.effects import CardTarget, Effect, Per
from ..design.facts import KeptFacts
from ..design.ids import PersonId
from ..design.scenes.landing import last_stage
from ..engine.core.ids import CardId
from .reading import Working
from .state import Finish

type Went = Mapping[Name, Value | frozenset[str]]
"""Who went and what was set as they left, by the name that asks for it. economy/went.py's `went` gives it."""


class _AsTheyWent:
    """The story as it is, under what the party left with."""

    def __init__(self, work: Working, went: Went) -> None:
        self.work, self.went = work, dict(went)

    @property
    def kept(self) -> Mapping[str, Value]:
        return {str(name): value for name, value in self.work.story.fixed.items()}

    def value(self, name: Name) -> Value | frozenset[str]:
        return self.went[name] if name in self.went else self.work.facts.value(name)

    def busy(self, person: PersonId) -> CardId | None:
        return self.work.facts.busy(person)

    def holds(self, when: Condition) -> bool:
        return KeptFacts(self.work.catalogue.rules, self.work.catalogue.whens, self).holds(when)

    def put(self, sets: Sets) -> None:
        self.work.put(sets)
        for state in sets:
            self.went.pop((Fact.STATE, state), None)


def done(work: Working, card: Card, finish: Finish, went: Went) -> tuple[Effect, ...]:
    """Puts the outcome's sets and then those of each mark that holds, and gives the pays. A mark's own set is seen by the marks
    after it and by the pays, over what the party left with."""
    then, last = _AsTheyWent(work, went), last_stage(card, finish.stage)
    for outcome in card.outcomes:
        if outcome.id == finish.outcome:
            then.put(outcome.sets)
    for mark in card.marks if last else ():
        if then.holds(mark.when):
            then.put(mark.sets)
    return tuple(e for e, stage in card.pays if _falls_due(card, e, stage, finish.stage, last)
                 and (then.holds(e.when) if finish.pays is None else e.id in finish.pays))


def _falls_due(card: Card, effect: Effect, stage: int | None, at: int, last: bool) -> bool:
    """What is paid for each of the card's own stages comes with every one, and all else at the stage named or the last."""
    if stage is not None:
        return stage == at
    return last or effect.per is Per.EACH and CardTarget(card.id) in effect.each
