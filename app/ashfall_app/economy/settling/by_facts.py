"""What the facts alone answer of the whole roster and of every question, kept until one of them changes."""
from collections.abc import Mapping
from fractions import Fraction

from ...design.catalogue import Catalogue
from ...design.conditions import Fact
from ...design.effects import StoreTarget
from ...design.evaluate import first
from ...design.facts import KeptFacts
from ...design.ids import PersonId
from ...design.until_change.same import Same
from ...engine.core.ids import StoreId
from ..shares import NONE

_PEOPLE, _COSTS = Same[tuple[PersonId, ...]](4), Same[tuple[Mapping[StoreId, Fraction], ...]](4)


def people_in(catalogue: Catalogue, facts: KeptFacts) -> tuple[PersonId, ...]:
    """The roster's, in its order, who are in town."""
    return _PEOPLE.of(facts.stands, lambda: tuple(person for person, cases in catalogue.people.items() if first(cases, facts.holds)))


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
