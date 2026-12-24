"""What the economy looks up again and again in a catalogue, worked out once."""
from collections.abc import Mapping
from dataclasses import dataclass, replace
from fractions import Fraction
from functools import cached_property, lru_cache

from ..design.cards import Again, Card
from ..design.catalogue import Catalogue
from ..design.effects import CardTarget, Do, Effect, Flow, Measured, On, Per, PlaceTarget, StoreTarget
from ..design.compile.heaps import on_heap
from ..design.parts.kept import Holder
from ..design.ids import EffectId, StateId
from ..engine.core.ids import CardId, StoreId
from .hands.gives import by_card, by_pay, handed
from .hands.hours import HAND_HOURS, by_awaited, changes_day, first_share, held_daily, owed_anew, owed_once, owed_season
from .hands.leaving import owed_by_card
from .limits.later import LATER, NOT_THE_TOWNS
from .limits.later import town_stores as town_stores
from .skills.tops import lift_of
from .stages import goes

HOURS = {Per.HOUR: 1, Per.DAY: 24, Per.WEEK: 168, Per.NIGHT: 12}
"""The `per` words that run evenly, and their hours. A NIGHT's are the dark ones, and what it brings comes at the dawn that ends it."""
FOOD = frozenset(StoreId(s) for s in ("meals", "roots", "meat", "smoked_strips"))
"""What people live on."""
NIGHTFALL = 12 * 3_600
"""Seconds from a dawn to the dusk after it, and from that to the next dawn (format.md, "Rates")."""
AMOUNTS = {On.STORE, On.NEED, On.YIELD}
"""The kinds that put something in a store or take it out."""
CAPS = {Per.STANDING, Per.ONCE}
"""A cap that is raised `once` stays up for as long as its `when` holds, as a standing one does."""
@dataclass(frozen=True)
class Plan:
    catalogue: Catalogue

    @cached_property
    def overruled(self) -> Mapping[EffectId, tuple[Effect, ...]]:
        """What takes over each effect while its `when` holds (EN5)."""
        out: dict[EffectId, tuple[Effect, ...]] = {}
        for effect in self.catalogue.effects.values():
            for older in effect.takes_over:
                out[older] = (*out.get(older, ()), effect)
        return out

    @cached_property
    def even(self) -> tuple[Effect, ...]:
        """Amounts that run by the hour, day or week."""
        return tuple(e for e in self._flows if e.per in HOURS and e.per is not Per.NIGHT and e.unit is None and e.every == 1)

    @cached_property
    def nightly(self) -> tuple[Effect, ...]:
        return tuple(e for e in self._flows if e.per is Per.NIGHT and e.unit is None)

    @cached_property
    def spoiling(self) -> tuple[Effect, ...]:
        return tuple(e for e in self._flows if spoils(e))

    @cached_property
    def uncapped(self) -> frozenset[StoreId]:
        """The stores that have no cap."""
        return frozenset(self.catalogue.heaps) | {store for e in self.catalogue.effects.values() if e.no_cap for store in town_stores(e)}

    @cached_property
    def _brought(self) -> tuple[Effect, ...]:
        waited = {EffectId(name) for names in NOT_THE_TOWNS.values() for name in names}
        return tuple(e for e in (on_heap(e, self.catalogue.heaps) for e in self.catalogue.effects.values())
                     if e.id not in LATER or e.id in waited and town_stores(e) and set(town_stores(e)) <= self.uncapped)

    @cached_property
    def _flows(self) -> tuple[Effect, ...]:
        """`times` changes others, and is in `scaling`."""
        return tuple(e for e in self._brought if e.on in AMOUNTS and e.op in (Do.ADD, Do.TAKE, Do.SET)
                     and town_stores(e) and not isinstance(e.amount, Measured))

    @cached_property
    def _firing(self) -> tuple[Effect, ...]:
        """What a card pays and an answer costs is asked for by the story, and isn't here, nor is what the season's bill takes."""
        passed_on = handed(self.catalogue) | {name for line in self.catalogue.bill for name in line.price}
        return tuple(e for e in self._flows if e.unit is None and e.id not in passed_on and e.per not in HOURS and fires(e))

    @cached_property
    def at_once(self) -> tuple[Effect, ...]:
        return tuple(e for e in self._firing if e.per is Per.ONCE)

    @cached_property
    def daily(self) -> tuple[Effect, ...]:
        """Hours held out of every day, the oldest first."""
        return tuple(e for e in self._brought if held_daily(e))

    @cached_property
    def day_changes(self) -> tuple[Effect, ...]:
        return tuple(e for e in self._brought if changes_day(e))

    @cached_property
    def owed_once(self) -> tuple[Effect, ...]:
        passed_on, trips = handed(self.catalogue), {c.id for c in self.catalogue.cards.values() if c.hours_out is not None}
        return tuple(e for e in self._brought if owed_once(e, trips) and e.id not in passed_on)

    @cached_property
    def owed_anew(self) -> tuple[Effect, ...]:
        return tuple(replace(e, each=()) for e in self._brought if owed_anew(e))

    @cached_property
    def owed_leaving(self) -> Mapping[CardId, tuple[Effect, ...]]:
        """Hours owed each time a card's party sets out, by card."""
        return owed_by_card(self.catalogue, self._brought)

    @cached_property
    def owed_season(self) -> tuple[Effect, ...]:
        return tuple(e for e in self._brought if owed_season(e))

    @cached_property
    def first_shares(self) -> tuple[Effect, ...]:
        return tuple(e for e in self._brought if first_share(e))

    @cached_property
    def lifts(self) -> tuple[Effect, ...]:
        """What lifts the top of a skill, in story order."""
        return tuple(e for e in self.catalogue.effects.values() if lift_of(e))

    @cached_property
    def awaiting(self) -> Mapping[EffectId, tuple[Effect, ...]]:
        """What pays after the hours of a rate, by that rate."""
        return by_awaited(self._brought)

    @cached_property
    def with_card(self) -> Mapping[CardId, tuple[Effect, ...]]:
        """What fires each time a card finishes, by card."""
        out: dict[CardId, tuple[Effect, ...]] = {}
        for effect in self._firing:
            for target in effect.each if effect.per is Per.EACH else ():
                if isinstance(target, CardTarget):
                    out[target.card] = (*out.get(target.card, ()), effect)
        return out

    @cached_property
    def feeding(self) -> frozenset[CardId]:
        """Jobs that people take food along to, as a price or as a need. They don't eat from the pot meanwhile."""
        priced = {c.id for c in self.jobs if any(FOOD.intersection(case.value) for case in c.inputs)}
        return frozenset(priced | {card for card, rates in self.with_card.items() for e in rates if e.on is On.NEED and FOOD.intersection(town_stores(e))})

    @cached_property
    def raiding(self) -> tuple[Effect, ...]:
        """The nights from one raid to the next (TIME), and what one takes of the town's stores (NEED)."""
        return tuple(e for e in self._brought if Flow.RAIDS in e.each and (
            e.on is On.TIME and e.unit == "nights" or e.on is On.NEED and town_stores(e) and not set(town_stores(e)) & NO_STORE))

    @cached_property
    def on_time(self) -> tuple[Effect, ...]:
        """What changes how long a job takes its people, by a fixed amount."""
        return tuple(e for e in self._brought if e.on is On.TIME and isinstance(e.amount, Fraction)
                     and (Flow.CROSSING in e.reaches or any(isinstance(t, CardTarget) for t in e.reaches)))

    @cached_property
    def with_use(self) -> Mapping[CardId, tuple[Effect, ...]]:
        """What comes with each thing a standing card uses or makes, by card."""
        out: dict[CardId, tuple[Effect, ...]] = {}
        for effect in self._firing:
            for target in effect.within if effect.per is Per.USED else ():
                if isinstance(target, CardTarget):
                    out[target.card] = (*out.get(target.card, ()), effect)
        return out

    @cached_property
    def on_card(self) -> Mapping[CardId, tuple[Effect, ...]]:
        """What changes what a hand-hour gives, by card."""
        return by_card(self._brought, self.standing)

    @cached_property
    def on_pay(self) -> Mapping[EffectId, tuple[Effect, ...]]:
        return by_pay(self._brought, self.catalogue.cards.values())

    @cached_property
    def draws(self) -> tuple[Effect, ...]:
        """What makes up an empty store out of a reserve, as much as the game works out (EN124)."""
        return tuple(e for e in self._brought if e.on is On.STORE and e.out_of is not None and e.per is Per.HOUR
                     and isinstance(e.amount, Measured))

    @cached_property
    def floors(self) -> Mapping[StoreId, tuple[Effect, ...]]:
        out: dict[StoreId, tuple[Effect, ...]] = {}
        for e in self._brought:
            for store in town_stores(e) if e.on is On.FLOOR else ():
                out[store] = (*out.get(store, ()), e)
        return out

    @cached_property
    def pooled(self) -> Mapping[EffectId, Effect]:
        """What can move only so much in all."""
        return {e.id: e for e in self._brought if e.pool is not None}

    @cached_property
    def beside(self) -> Mapping[EffectId, tuple[EffectId, ...]]:
        """What goes out beside each rate that an empty store shuts."""
        out: dict[EffectId, tuple[EffectId, ...]] = {}
        for e in self._brought:
            if e.goes_out_with is not None:
                out[e.goes_out_with] = (*out.get(e.goes_out_with, ()), e.id)
        return out

    @cached_property
    def scaling(self) -> tuple[Effect, ...]:
        """What multiplies the needs of a store, and the yields by the day that multiply what a rate brings in."""
        needs = tuple(e for e in self._brought if e.on is On.NEED and e.op is Do.TIMES and town_stores(e))
        return needs + tuple(e for e in self._brought if e.on is On.YIELD and e.op is Do.TIMES and e.per in HOURS and e.unit is None
                             and any(shares_in(e, flow) for flow in self._flows))

    @cached_property
    def caps(self) -> Mapping[StoreId, tuple[Effect, ...]]:
        out: dict[StoreId, tuple[Effect, ...]] = {}
        for e in self._brought:
            if e.on is On.CAP and e.per in CAPS and e.unit is None and e.held_in is None:
                for store in town_stores(e):
                    out[store] = (*out.get(store, ()), e)
        return out

    @cached_property
    def cellar(self) -> Mapping[StoreId, tuple[Effect, ...]]:
        """What the cellar holds of each store, on top of the store's own cap."""
        kept = [e for e in self._brought if e.on is On.CAP and e.held_in is Holder.CELLAR]
        return {store: tuple(e for e in kept if store in town_stores(e)) for e in kept for store in town_stores(e)}

    @cached_property
    def standing(self) -> tuple[Card, ...]:
        return tuple(c for c in self.catalogue.cards.values() if c.standing is not None)

    @cached_property
    def jobs(self) -> tuple[Card, ...]:
        return tuple(c for c in self.catalogue.cards.values() if goes(c))

    @cached_property
    def settable(self) -> tuple[Card, ...]:
        return tuple(c for c in self.catalogue.cards.values() if c.settings)

    @cached_property
    def returning(self) -> tuple[Card, ...]:
        """Cards that start afresh by themselves."""
        return tuple(c for c in self.jobs if c.again is not None and c.again is not Again.TAP)

    @cached_property
    def takers(self) -> tuple[Card, ...]:
        return tuple(c for c in self.jobs if c.takes_over)

    @cached_property
    def builds(self) -> tuple[Card, ...]:
        return tuple(c for c in self.catalogue.cards.values() if c.standing is None and any(case.value for case in c.inputs))

    @cached_property
    def measured(self) -> frozenset[StateId]:
        return frozenset(s.id for s in self.catalogue.states.values() if s.measured)


NO_STORE = {HAND_HOURS, StoreId("loads"), StoreId("carry_loads"), StoreId("cart_days")}
"""What a rate names like a store and is hours owed, or room on a cart. Claims (hands/claims.py) and item S1 bring those."""


def fires(effect: Effect) -> bool:
    """It is `once`, or `each` time a card finishes, or for each thing a standing card uses or makes. Any other waits for something
    that no card does, such as a raid or a state's count going up."""
    if set(town_stores(effect)) & NO_STORE or effect.out_of is not None or effect.after is not None:
        return False
    if effect.per is Per.EACH:
        return bool(effect.each) and all(isinstance(t, CardTarget) for t in effect.each)
    return effect.per is Per.ONCE or effect.per is Per.USED and bool(effect.each) and all(isinstance(t, StoreTarget) for t in effect.each)


def starts(effect: Effect) -> bool:
    """What the town's store holds as its count begins. One with a scope is of some other place's store."""
    return effect.on is On.STORE and effect.op is Do.SET and effect.per is Per.ONCE and effect.scope is None and effect.unit is None


def shares_in(share: Effect, rate: Effect) -> bool:
    """A yield by the day multiplies what a rate brings into a store that both reach, where both name the same scope."""
    return (rate.on is On.STORE and rate.op is Do.ADD and bool(set(share.within) & set(rate.within))
            and bool(set(town_stores(share)) & set(town_stores(rate))))


def spoils(effect: Effect) -> bool:
    """A part of what is there, lost by the day or night, or once a season. A season's part of anything but a place's stores, such as
    what some beds bear, is something else."""
    by_season = effect.per is Per.SEASON and bool(town_stores(effect)) and all(isinstance(w, PlaceTarget) for w in effect.within)
    return effect.unit == "fraction" and effect.on in (On.STORE, On.NEED) and (effect.per in (Per.DAY, Per.NIGHT) or by_season)


class _ById:
    """A catalogue can't be hashed, and one process has one or two."""

    def __init__(self, catalogue: Catalogue) -> None:
        self.catalogue = catalogue

    def __hash__(self) -> int:
        return id(self.catalogue)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _ById) and other.catalogue is self.catalogue


@lru_cache(maxsize=8)
def _plan(key: _ById) -> Plan:
    return Plan(key.catalogue)


def plan_of(catalogue: Catalogue) -> Plan:
    return _plan(_ById(catalogue))
