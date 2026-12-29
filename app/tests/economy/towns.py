"""A small save and the facts about it, for the economy's scenarios."""
from collections.abc import Mapping
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import EffectId, PersonId
from ashfall_app.economy.plan import NIGHTFALL
from ashfall_app.economy.stores import put
from ashfall_app.economy.placing.record import NO_TOWN_MIXES
from ashfall_app.economy.state import CardState, Economy, Orders, RaidState
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units

HUNG: Mapping[Name, Value] = {(Fact.DONE, "hang_pot"): True}
"""The player has hung the pot, which is what opens cook_pot (SC43): for a town told as facts."""
HUNG_CARD: Mapping[CardId, CardState] = {CardId("hang_pot"): CardState(stage=1)}
"""The same for a town that is a save."""


class Told:
    """A save's own facts, as a test gives them."""

    def __init__(self, facts: Mapping[Name, Value]) -> None:
        self.facts = facts
        self.kept: dict[str, Value] = {}

    def value(self, name: Name) -> Value | frozenset[str]:
        fact, ident = name
        return self.facts.get((Fact.STATE, ident) if fact is Fact.SET else name)

    def busy(self, person: PersonId) -> CardId | None:
        return None


def facts_of(catalogue: Catalogue, facts: Mapping[Name, Value]) -> KeptFacts:
    rules = {str(s.id): s.rule for s in catalogue.states.values() if s.rule is not None}
    return KeptFacts(rules, {b.id: b.when for b in catalogue.beats.values()}, Told(facts))


def past(economy: Economy, *rates: str) -> Economy:
    """The same town, with these `once` rates long since fired."""
    return replace(economy, spent={**economy.spent, **{EffectId(name): 1 for name in rates}})


def holding(time: int = 0, **stores: int) -> Economy:
    """A town whose dawns are at every whole day."""
    return Economy(time, {StoreId(s): put(units(n), time) for s, n in sorted(stores.items())}, {}, {}, (), {}, (), (), (),
                   (), {}, NO_TOWN_MIXES, Orders((), (), (), (), None, {}), (), RaidState({}, frozenset(), ()), frozenset(), {}, {},
                   time // 86_400 * 86_400 + NIGHTFALL)
