"""What the facts alone answer of the whole roster and of every question, kept until one of them changes."""
from collections.abc import Collection, Mapping
from fractions import Fraction

from ...design.catalogue import Catalogue
from ...design.conditions import Fact, Value
from ...design.effects import StoreTarget
from ...design.evaluate import first
from ...design.compile.page import WHERE
from ...design.facts import KeptFacts
from ...design.ids import PersonId, StateId
from ...design.records import Answer, Question
from ...design.until_change.same import Same
from ...engine.core.ids import StoreId
from ..shares import NONE
from ..state import Hurt

LOST = frozenset({"dead", "hollowed", "gone"})
"""What a person's own state says of somebody who isn't coming back."""

_PEOPLE, _COSTS = Same[dict[frozenset[PersonId], tuple[PersonId, ...]]](4), Same[tuple[Mapping[StoreId, Fraction], ...]](4)
_HURT, _BUT_HURT = Same[tuple[PersonId, ...]](4), Same[frozenset[PersonId]](4)


def people_in(catalogue: Catalogue, facts: KeptFacts, hurts: tuple[Hurt, ...]) -> tuple[PersonId, ...]:
    """The roster's, in its order, who are in town: by their records, and whoever only being hurt keeps out of it once they are up."""
    known = _PEOPLE.of(facts.stands, dict[frozenset[PersonId], tuple[PersonId, ...]])
    up = but_hurt(catalogue, facts).intersection(hurt.person for hurt in hurts if hurt.up)
    if up not in known:
        known[up] = tuple(person for person, cases in catalogue.people.items() if person in up or first(cases, facts.holds))
    return known[up]


def but_hurt(catalogue: Catalogue, facts: KeptFacts) -> frozenset[PersonId]:
    """Whom only being hurt keeps out of town."""
    return _BUT_HURT.of(facts.stands, lambda: frozenset(
        person for person in said_hurt(catalogue, facts) if first(catalogue.people[person], _well(facts, person).holds)))


def read_by(catalogue: Catalogue, facts: KeptFacts, up: Collection[PersonId]) -> Mapping[PersonId, KeptFacts]:
    """Each of those, who are all drawn in town, with the facts their records are read by: as they are while they are in bed,
    and once they are up as though their state said that they are in town."""
    return {person: _well(facts, person) if person in up else facts for person in but_hurt(catalogue, facts)}


def _well(facts: KeptFacts, person: PersonId) -> KeptFacts:
    return facts.supposing({(Fact.STATE, state_of(person)): "town"})


def said_hurt(catalogue: Catalogue, facts: KeptFacts) -> tuple[PersonId, ...]:
    """Whoever's own state says that they are hurt, the player with them, in the roster's order."""
    return _HURT.of(facts.stands, lambda: tuple(
        person for person in catalogue.people if state_of(person) in catalogue.states and facts.value((Fact.STATE, state_of(person))) == "hurt"))


def lives_at(facts: KeptFacts, person: PersonId) -> Value | frozenset[str]:
    """What the person's own state says of where they are."""
    return facts.value((Fact.STATE, state_of(person)))


def off_for_good(facts: KeptFacts, person: PersonId) -> bool:
    return lives_at(facts, person) in LOST


def state_of(person: PersonId) -> StateId:
    """The state that says where they are."""
    return StateId(WHERE.get(person, f"{person}_is"))


def answers_take(catalogue: Catalogue, facts: KeptFacts) -> tuple[Mapping[StoreId, Fraction], ...]:
    """What each answer to an open question takes of the stores, and each change that an answer given can still be put to."""
    return _COSTS.of(facts.stands, lambda: _costs(catalogue, facts))


def _costs(catalogue: Catalogue, facts: KeptFacts) -> tuple[Mapping[StoreId, Fraction], ...]:
    out: list[Mapping[StoreId, Fraction]] = []
    for question in catalogue.questions.values():
        for answer in question.answers if facts.value((Fact.OPEN, question.id)) else _changes(question, facts):
            cost: dict[StoreId, Fraction] = {}
            for effect in first(answer.cost, facts.holds) or ():
                for target in effect.reaches:
                    if isinstance(target, StoreTarget) and isinstance(effect.amount, Fraction):
                        cost[target.store] = cost.get(target.store, NONE) + effect.amount
            out.append(cost)
    return tuple(out)


def _changes(question: Question, facts: KeptFacts) -> tuple[Answer, ...]:
    """What the answer that stands can be changed to now. A question with changes keeps its answer in the state of its name."""
    if not question.changes or facts.value((Fact.STATE, question.id)) is None or not facts.holds(question.until):
        return ()
    return tuple(answer for answer in question.changes if facts.holds(answer.when))
