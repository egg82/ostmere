"""Facts as a party left with them: who went, and what was set as they did (EN40)."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ..design.catalogue import Catalogue
from ..design.conditions import Fact, Facts, Name, Value
from ..design.effects import CardTarget, Effect, On
from ..design.facts import KeptFacts
from ..design.ids import WALK_ALONE, PersonId, StateId, alone
from ..design.parts.worked_out import counted
from ..design.until_change.same import Same
from ..engine.core.ids import CardId
from .state import CardState, Economy, Trip
from .stores import Town, acts

HOME = "home:"
"""A tally by person: when they were last back from a job. Absent for somebody who has been on none."""
_HELD: Same[Mapping[CardId, tuple[Effect, ...]]] = Same()


class _Over:
    def __init__(self, facts: Facts, over: Mapping[Name, Value | frozenset[str]]) -> None:
        self.facts, self.over = facts, over
        self.kept: dict[str, Value] = {}

    def value(self, name: Name) -> Value | frozenset[str]:
        return self.over[name] if name in self.over else self.facts.value(name)

    def busy(self, person: PersonId) -> CardId | None:
        return self.facts.busy(person)


def over(town: Town, put: Mapping[Name, Value | frozenset[str]]) -> Facts:
    if not put:
        return town.facts
    catalogue = town.plan.catalogue
    rules = {str(s.id): s.rule for s in catalogue.states.values()
             if s.rule is not None and not counted(s) and (s.fixed is None or not town.facts.holds(s.fixed))}
    return KeptFacts(rules, {b.id: b.when for b in catalogue.beats.values()}, _Over(town.facts, put))


def went(card: CardId, trip: Trip | None, settings: Mapping[StateId, Value]) -> Mapping[Name, Value | frozenset[str]]:
    """What a finished card's marks read in place of how things are: who went, and its settings as they were when it started
    (EN40). story.steps.card_done takes it."""
    out: dict[Name, Value | frozenset[str]] = {(Fact.STATE, s): v for s, v in settings.items()}
    if trip:
        out |= {(Fact.SENT, card): frozenset(str(p) for p in trip.people), (Fact.PARTY, card): len(trip.people)}
    return out


def as_it_went(town: Town, card: CardId, trip: Trip | None, settings: Mapping[StateId, Value]) -> Facts:
    """The same for the rates that fire with the card, after its marks."""
    return over(town, went(card, trip, settings))


def acts_on(leaving: Town, effect: Effect, trip: Trip | None) -> bool:
    """`leaving` has the facts as the party left. A rate with a person acts only on a trip that person is on, and one on a walk
    alone only where the player and nobody else went."""
    there = (*trip.people, *trip.along) if trip else ()
    return acts(leaving, effect) and (effect.person is None or effect.person in there) and (effect.scope != WALK_ALONE or alone(there))


def walkers(effect: Effect, card: CardId, trip: Trip | None, before: Mapping[StateId, Value]) -> Fraction:
    """How many times a rate counts for one walk: once, or once for each walker it counts."""
    if effect.walkers is None:
        return Fraction(1)
    count = len(trip.people) - effect.walkers.less if trip else 0
    if (most := effect.walkers.most) and most.card == card:
        had = before.get(most.less)
        count = min(count, most.of - (had if isinstance(had, int) else 0))
    return Fraction(max(0, count))


def before_marks(town: Town, card: CardId) -> Mapping[StateId, Value]:
    """What the rates that fire with this card read as it stood before the walk's own marks."""
    out: dict[StateId, Value] = {}
    for effect in town.plan.with_card.get(card, ()):
        if effect.walkers and (most := effect.walkers.most) and most.card == card:
            value = town.facts.value((Fact.STATE, most.less))
            assert not isinstance(value, frozenset)
            out[most.less] = value
    return out


def as_set(town: Town, state: CardState) -> Facts:
    return over(town, {(Fact.STATE, s): v for s, v in state.settings.items()})


def back_home(economy: Economy, people: tuple[PersonId, ...]) -> Economy:
    return replace(economy, tallies={**economy.tallies, **{HOME + p: economy.time for p in people}}) if people else economy


def _holds(catalogue: Catalogue) -> Mapping[CardId, tuple[Effect, ...]]:
    """The caps of a card whose party comes home between its loads, by each card they reach."""
    out: dict[CardId, tuple[Effect, ...]] = {}
    for effect in catalogue.effects.values():
        source = catalogue.cards.get(CardId(effect.scope or ""))
        if effect.on is On.CAP and source and source.home_between:
            for target in effect.reaches:
                if isinstance(target, CardTarget):
                    out[target.card] = (*out.get(target.card, ()), effect)
    return out


def kept_home(town: Town, card: CardId) -> frozenset[PersonId]:
    """Whoever such a cap keeps off this card: the last who carried, at home or out."""
    out = set[PersonId]()
    for effect in _HELD.of(town.plan.catalogue, lambda: _holds(town.plan.catalogue)).get(card, ()):
        carried = town.economy.cards.get(CardId(effect.scope or ""))
        if carried and carried.last_trip and acts(town, effect):
            out.update(carried.last_trip.people)
    return frozenset(out)
