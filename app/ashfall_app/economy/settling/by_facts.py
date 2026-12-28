"""What the facts alone answer of the whole roster and of every question, kept until one of them changes."""
from collections.abc import Mapping
from fractions import Fraction

from ...design.catalogue import Catalogue
from ...design.conditions import Fact
from ...design.effects import StoreTarget
from ...design.evaluate import first
from ...design.compile.page import WHERE
from ...design.facts import KeptFacts
from ...design.ids import PersonId, StateId
from ...design.until_change.same import Same
from ...engine.core.ids import StoreId
from ..shares import NONE
from ..state import Hurt

_PEOPLE, _COSTS = Same[tuple[PersonId, ...]](4), Same[tuple[Mapping[StoreId, Fraction], ...]](4)
_HURT, _BUT_HURT = Same[tuple[PersonId, ...]](4), Same[frozenset[PersonId]](4)


def people_in(catalogue: Catalogue, facts: KeptFacts, hurts: tuple[Hurt, ...]) -> tuple[PersonId, ...]:
    """The roster's, in its order, who are in town: by their records, and whoever only being hurt keeps out of it once they are up."""
    here = _PEOPLE.of(facts.stands, lambda: tuple(person for person, cases in catalogue.people.items() if first(cases, facts.holds)))
    but_hurt = _BUT_HURT.of(facts.stands, lambda: frozenset(
        person for person in said_hurt(catalogue, facts)
        if first(catalogue.people[person], facts.supposing({(Fact.STATE, _is(person)): "town"}).holds)))
    up = but_hurt and but_hurt & {hurt.person for hurt in hurts if hurt.up}
    return tuple(person for person in catalogue.people if person in up or person in here) if up else here


def said_hurt(catalogue: Catalogue, facts: KeptFacts) -> tuple[PersonId, ...]:
    """Whoever's own state says that they are hurt, the player with them, in the roster's order."""
    return _HURT.of(facts.stands, lambda: tuple(
        person for person in catalogue.people if _is(person) in catalogue.states and facts.value((Fact.STATE, _is(person))) == "hurt"))


def _is(person: PersonId) -> StateId:
    return StateId(WHERE.get(person, f"{person}_is"))


def answers_take(catalogue: Catalogue, facts: KeptFacts) -> tuple[Mapping[StoreId, Fraction], ...]:
    """What each answer to an open question takes of the stores."""
    return _COSTS.of(facts.stands, lambda: _costs(catalogue, facts))


def _costs(catalogue: Catalogue, facts: KeptFacts) -> tuple[Mapping[StoreId, Fraction], ...]:
    out: list[Mapping[StoreId, Fraction]] = []
    for question in catalogue.questions.values():
        for answer in question.answers if facts.value((Fact.OPEN, question.id)) else ():
            cost: dict[StoreId, Fraction] = {}
            for effect in first(answer.cost, facts.holds) or ():
                for target in effect.reaches:
                    if isinstance(target, StoreTarget) and isinstance(effect.amount, Fraction):
                        cost[target.store] = cost.get(target.store, NONE) + effect.amount
            out.append(cost)
    return tuple(out)
