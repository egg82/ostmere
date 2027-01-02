"""The walkers' bar (2045): how much the warm streets have taken of somebody, 0 to 100. The player's stays at 0."""
from collections.abc import Mapping
from dataclasses import replace

from ...design.cards import Card
from ...design.catalogue import Catalogue
from ...design.conditions import Fact
from ...design.effects import CardTarget, Do, Effect, Measured, On, Per, StateTarget
from ...design.ids import PLAYER, PersonId, StateId
from ...design.until_change.same import Same
from ...engine.core.ids import CardId
from ..settling.by_facts import people_in
from ..stages import TOWN
from ..state import Economy, Trip
from ..stores import Town, acts
from ..cardlife.on_it import on_it

BAR = "bar:"
"""A tally by person. Absent at 0."""
FULL = 100
TAKEN = StateId("taken_is")
"""Whoever it names has a full bar, which never goes down."""
WALKER, LEADER = (Measured("game:walker"),), (Measured("game:leader"),)
AT_HOME = (StateTarget(StateId("at_home")),)
_WALKS, _NIGHTS = Same[Mapping[CardId, tuple[Effect, ...]]](), Same[tuple[Effect, ...]]()


def of_a_walk(effect: Effect) -> bool:
    """It is read as the walk comes home. One that sets says that nothing of the walk counts."""
    does = effect.op is Do.ADD and effect.reaches in (WALKER, LEADER) or effect.op is Do.SET and effect.amount == 0
    return effect.on is On.MARK and effect.per is Per.EACH and does and bool(effect.each) and all(isinstance(t, CardTarget) for t in effect.each)


def of_a_night(effect: Effect) -> bool:
    return effect.on is On.MARK and effect.per is Per.NIGHT and effect.op is Do.ADD and effect.reaches == AT_HOME


def _by_card(catalogue: Catalogue) -> Mapping[CardId, tuple[Effect, ...]]:
    out: dict[CardId, tuple[Effect, ...]] = {}
    for effect in filter(of_a_walk, catalogue.effects.values()):
        for target in effect.each:
            if isinstance(target, CardTarget):
                out[target.card] = (*out.get(target.card, ()), effect)
    return out


def _acting(town: Town, card: CardId) -> tuple[Effect, ...]:
    made = town.plan.catalogue
    return tuple(e for e in _WALKS.of(made, lambda: _by_card(made)).get(card, ()) if acts(town, e))


def _nights(town: Town) -> tuple[Effect, ...]:
    made = town.plan.catalogue
    return tuple(e for e in _NIGHTS.of(made, lambda: tuple(filter(of_a_night, made.effects.values()))) if acts(town, e))


def stands(town: Town, person: PersonId) -> int:
    if person == PLAYER:
        return 0
    return FULL if town.facts.value((Fact.STATE, TAKEN)) == person else min(FULL, town.economy.tallies.get(BAR + person, 0))


def puts(town: Town, card: CardId, person: PersonId, people: tuple[PersonId, ...]) -> int:
    """What one walk of the card puts on a person's bar, with these as its party. Whoever is named first leads, and the player wherever
    they are along."""
    rates = _acting(town, card)
    if person == PLAYER or any(e.op is Do.SET for e in rates):
        return 0
    leads = PLAYER not in people and people[:1] == (person,)
    return sum(int(e.amount) for e in rates if not isinstance(e.amount, Measured) and (e.reaches == WALKER or leads))


def fills(town: Town, card: Card, person: PersonId, people: tuple[PersonId, ...] = ()) -> bool:
    """The walk would fill it."""
    more = puts(town, card.id, person, people)
    return more > 0 and stands(town, person) + more >= FULL


def seen(town: Town, card: CardId) -> bool:
    """The card's board shows the bars: a walk of it counts, and the nights have begun to."""
    return bool(_acting(town, card)) and bool(_nights(town))


def walked(town: Town, economy: Economy, card: CardId, trip: Trip) -> Economy:
    """The walk is home. `town` has the facts from before the card's own marks, which end what a keeper bought."""
    people = (*trip.people, *trip.along)
    more = {BAR + p: n for p in people if (n := puts(town, card, p, people))}
    return replace(economy, tallies={**economy.tallies, **{name: min(FULL, economy.tallies.get(name, 0) + n) for name, n in more.items()}}) if more else economy


def _far(card: Card) -> bool:
    """Its people sleep away from home."""
    return card.place != TOWN and bool(card.hours_out)


def paled(town: Town) -> Economy:
    """A night at home, for everybody who had one."""
    tallies, catalogue = town.economy.tallies, town.plan.catalogue
    had = {name: n for name, n in tallies.items() if name.startswith(BAR)}
    less = sum(int(e.amount) for e in _nights(town) if not isinstance(e.amount, Measured)) if had else 0
    if not less:
        return town.economy
    out = {p for card, state in town.economy.cards.items() if state.trip and _far(catalogue.cards[card]) for p in on_it(catalogue, state)}
    home = {BAR + p for p in people_in(catalogue, town.facts, town.economy.hurts) if p not in out}
    left = {name: max(0, n + less) if name in home else n for name, n in had.items()}
    return replace(town.economy, tallies={**{name: n for name, n in tallies.items() if name not in had}, **{name: n for name, n in left.items() if n}})
