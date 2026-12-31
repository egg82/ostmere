"""Whom the town's picture draws though the roster doesn't count them in town (1159)."""
from collections.abc import Collection

from ...design.catalogue import Catalogue
from ...design.conditions import Atom, Condition, Fact, Join, Op
from ...design.facts import KeptFacts
from ...design.ids import PersonId
from ...economy.settling.by_facts import lives_at, state_of

EDGE = "edge"
"""What somebody's state says while they are here and haven't been taken in. At the post or on a road they stay away, as their tile says."""


def not_counted(catalogue: Catalogue, facts: KeptFacts, met: Collection[PersonId]) -> frozenset[PersonId]:
    """Those of `met` at the edge, whose state can bring them into town, and whose record in force is for that very state: one for any
    state would draw them wherever they are. Being drawn makes somebody met, so nobody unmet is ever among them."""
    out = set[PersonId]()
    for person in met:
        state = catalogue.states.get(state_of(person))
        if state is None or "town" not in state.values or lives_at(facts, person) != EDGE:
            continue
        record = next((s for s in catalogue.screens if s.kind == "people" and s.id == person and facts.holds(s.when)), None)
        if record is not None and _names(record.when, Atom(Fact.STATE, state_of(person), Op.IS, EDGE)):
            out.add(person)
    return frozenset(out)


def _names(when: Condition, own: Atom) -> bool:
    return when == own or isinstance(when, Join) and any(_names(part, own) for part in when.parts)
