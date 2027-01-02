"""How long a card's walk takes with the rates on its time: its own seconds, and the crossing's."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.cards import ByParty, Card
from ...design.conditions import Atom, Fact, Op
from ...design.effects import CardTarget, Do, Effect, Event, Flow, Measured, Per, StateTarget
from ...design.ids import alone
from ..state import Economy, Trip
from ..stores import Town, acts, number_of
from .road_loads import UNPLACED, unplaced

HOUR = 3600
SECONDS = {"hours": HOUR, None: 24 * HOUR, "days": 24 * HOUR, "nights": 24 * HOUR}
"""What a rate on a walk's time counts in. One with no unit is in days (format.md, "Rates")."""
BOTH_WAYS: Mapping[Event, int] = {Event("game:crossing_one_way"): 2}
"""What happens so many times on one crossing, over the flats and back."""
AT_WATCH = Atom(Fact.STATE, "at_watch", Op.TRUE, None)
"""The player is staying over there between jobs, so a party that is only them has no crossing (1294)."""


def with_rates(town: Town, card: Card, seconds: int, trip: Trip | None) -> int:
    return int(sum(hours_of(town, card, seconds, trip)))


def hours_of(town: Town, card: Card, seconds: int, trip: Trip | None) -> tuple[Fraction, Fraction]:
    """Seconds of its own and of the crossing. A rate that sets the time stands in for the base, those that add to it come on top,
    and then those that multiply it. `trip` is who goes, None while nobody would."""
    crossing, own = Fraction(0), Fraction(seconds)
    acting = [e for e in town.plan.on_time if _reaches(card, e) and acts(town, e)]
    for effect in sorted(acting, key=lambda e: (Do.SET, Do.ADD, Do.TAKE, Do.TIMES, Do.DIVIDE).index(e.op)):
        assert isinstance(effect.amount, Fraction)
        if effect.op is Do.TIMES or effect.op is Do.DIVIDE:
            own = own * effect.amount if effect.op is Do.TIMES else own / effect.amount
            continue
        by = effect.amount * SECONDS[effect.unit] * _times(town, effect, card, trip)
        if Flow.CROSSING in effect.reaches:
            crossing += -by if effect.op is Do.TAKE else by
        else:
            own = by if effect.op is Do.SET else own - by if effect.op is Do.TAKE else own + by
    if town.facts.holds(AT_WATCH) and _the_player(card, trip):
        crossing = Fraction(0)
    return max(Fraction(0), own), max(Fraction(0), crossing)


def half(town: Town, card: Card, trip: Trip | None) -> int:
    """Seconds of the one way over the flats, there or back."""
    return int(hours_of(town, card, 0, trip)[1] / 2)


def set_out(town: Town, card: Card) -> Economy:
    """A party on a job in a street has just left: its `back_at` is when what it does over there is done (cardlife/same_stay.py)."""
    state = town.economy.cards[card.id]
    if state.trip is None or state.ends is None or card.street is None or not card.crosses or (card.stages or 1) > 1:
        return town.economy
    trip = replace(state.trip, back_at=state.ends - half(town, card, state.trip))
    return replace(town.economy, cards={**town.economy.cards, card.id: replace(state, trip=trip)})


def _the_player(card: Card, trip: Trip | None) -> bool:
    """The whole party is the player: those who go, else everybody the card could take."""
    if trip and (trip.people or trip.along):
        return alone((*trip.people, *trip.along))
    doer = card.doer
    return isinstance(doer, ByParty) and not doer.along and alone((*doer.come, *doer.if_empty))


def _reaches(card: Card, effect: Effect) -> bool:
    at = CardTarget(card.id)
    if effect.meant is not None or effect.unit not in SECONDS or effect.within and any(isinstance(w, CardTarget) for w in effect.within) and at not in effect.within:
        return False
    counted = [t for t in effect.each if isinstance(t, CardTarget)]
    if effect.per not in (Per.EACH, Per.STANDING) or counted and at not in counted:
        return False
    if any(isinstance(t, Event) and t not in BOTH_WAYS or isinstance(t, Measured) and t != UNPLACED for t in effect.each):
        return False
    return at in effect.reaches or card.crosses and Flow.CROSSING in effect.reaches


def _times(town: Town, effect: Effect, card: Card, trip: Trip | None) -> Fraction:
    """Once for the trip, or once for each of what a state counts, or of the loads that the party has no room for."""
    if UNPLACED in effect.each:
        return unplaced(town, card, trip)
    if any(isinstance(t, StateTarget) for t in effect.each):
        return number_of(town, effect.each)
    return Fraction(max((BOTH_WAYS[t] for t in effect.each if isinstance(t, Event)), default=1))
