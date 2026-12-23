"""What the economy looks up again and again in a catalogue, worked out once."""
from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from functools import cached_property, lru_cache

from ..design.cards import Card
from ..design.catalogue import Catalogue
from ..design.effects import CardTarget, Do, Effect, Flow, Holder, Measured, On, Per, PlaceTarget, StoreTarget
from ..design.ids import EffectId, PlaceId, StateId
from ..engine.core.ids import CardId, StoreId
from .hands.gives import by_card, by_pay
from .hands.hours import HAND_HOURS, by_awaited, first_share, held_daily, owed_once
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
OUTGOING = {On.NEED}
"""The kinds whose amount is written as what is taken."""
OWN_STORES = {(PlaceId("post"), StoreId("charcoal")), (PlaceId("post"), StoreId("meals"))}
"""A place and what it keeps in a store of its own. Item S3 gives them those stores (EN117); until then their flows and caps
stand still, and never touch the town's."""
OWED_RATES: Mapping[str, tuple[str, ...]] = {
    "L3": ("iii-9/r_reserve_draw",),
    "E3": ("iv-3/r_unpick_arcana",),
    "E5": ("iv-2/r_clerks_bed", "iv-3/r_water_bed", "iv-3/r_bedstones_low", "iv-3/r_bedstones_full"),
    "E10": ("ii-2/r_site_elk_spoils", "i-6/r_ash_beds", "ii-6/r_frost_beds", "i-3/r_lye_cover", "iii-5/r_melt_small", "iii-5/r_melt_next",
            "iii-5/r_melt_after"),
    "S1": ("i-4/r_lamps", "ii-4/r_hers_carts"),
    "S2": ("iii-5/r_greens_early", "iii-5/r_greens_tired", "iii-4/r_bank_bare", "iii-4/r_barley_sprout", "iii-7/r_greens_pot",
           "ii-7/r_edward_beds", "iii-4/r_hold_ash", "iii-6/r_thin_source", "iii-7/r_thin_older", "iii-4/r_feed_cost", "iii-5/r_wall_fog",
           "iii-5/r_wall_kept", "iii-5/r_forge_down", "iii-8/r_salt_light"),
    "S3": ("ii-2/r_site_patch_share", "ii-4/r_hers_fire", "iii-4/r_at_post", "iii-5/r_home_regrow", "iii-5/r_post_town", "iii-6/r_relit_town",
           "iv-6/r_pupil_metal", "iv-7/r_crack_lens", "iv-7/r_lodge_stones", "iii-1/r_chitin_pane", "ii-3/r_robert_wood", "iv-4/r_ambrose_wood",
           "ii-2/r_patch_used", "ii-4/first_cart/pays/0", "iii-6/carry_post/pays/0"),
    "S4": ("iii-4/r_deep_paper", "iii-5/r_sacks_saved", "iii-8/r_first_goods", "iii-8/r_run_oil", "iii-8/r_run_ruddle", "iii-8/r_haul_melt",
           "iii-8/r_haul_dig", "iii-8/r_fed_bed", "iii-8/r_fed_bed_low", "iii-8/r_fed_pans_low", "iv-1/r_sheet_load", "iv-1/r_clerk_load",
           "iv-1/r_run_more", "iv-1/r_run_less", "iv-1/r_run_gut_more", "iv-1/r_run_gut_less", "iv-1/r_run_again",
           "iv-3/r_water_load", "iv-4/r_letter_space", "iv-6/r_deep_trip", "iv-6/r_water_shut", "iv-6/r_cold_shut", "ii-5/r_hair_pelt",
           "ii-5/r_hair_ward", "ii-2/r_fog_food", "iv-1/price_run/pays/0"),
    "S5": ("iv-2/r_cold_paper", "iv-3/r_water_cold_paper", "ii-1/r_fish_back", "iv-4/r_lens_crates", "iv-4/r_lens_crate", "iv-5/r_row_jars",
           "iv-6/r_cold_burn_wood"),
    "S6": ("iii-8/r_bundles_rot", "v-2/r_gully_cauk", "v-3/r_lit_cauk", "v-5/r_house_far_cauk", "v-5/r_crock_keep",
           "v-5/r_crock_gone"),
    "S7": ("after-the-ending/r_lead_roof", "after-the-ending/r_rim_half"),
}
"""Rates that nothing does yet, by the item that brings each, beside those that economy/owners.py counts by kind. An item takes its
own off as it builds them, and none is ever added."""
NOT_THE_TOWNS: Mapping[str, tuple[str, ...]] = {
    "L3": ("iii-9/r_reserve_kept", "iii-9/r_reserve_margin", "iii-9/r_reserve_grown", "iii-9/r_feast_reserve",
           "iv-7/r_oil_floor", "iv-7/r_oil_floor_raised"),
    "S3": ("iii-5/r_home_pool",),
    "S5": ("iii-6/r_read_wrappers",),
}
"""Rates that read as if they were a town store's, and are of something else: a load, a pool or the reserve, whose two stores
have no cap rule yet, so that nothing fills them. Each with the item whose it is."""
LATER = frozenset(EffectId(name) for table in (OWED_RATES, NOT_THE_TOWNS) for names in table.values() for name in names)
"""None of these acts."""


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
    def _brought(self) -> tuple[Effect, ...]:
        return tuple(e for e in self.catalogue.effects.values() if e.id not in LATER)

    @cached_property
    def _flows(self) -> tuple[Effect, ...]:
        """`times` changes others, and is in `scaling`."""
        return tuple(e for e in self._brought if e.on in AMOUNTS and e.op in (Do.ADD, Do.TAKE, Do.SET)
                     and town_stores(e) and not isinstance(e.amount, Measured))

    @cached_property
    def _firing(self) -> tuple[Effect, ...]:
        """What a card pays and an answer costs is asked for by the story, and isn't here."""
        passed_on = handed(self.catalogue)
        return tuple(e for e in self._flows if e.unit is None and e.id not in passed_on and e.per not in HOURS and fires(e))

    @cached_property
    def at_once(self) -> tuple[Effect, ...]:
        return tuple(e for e in self._firing if e.per is Per.ONCE)

    @cached_property
    def daily(self) -> tuple[Effect, ...]:
        """Hours held out of every day, the oldest first."""
        return tuple(e for e in self._brought if held_daily(e))

    @cached_property
    def owed_once(self) -> tuple[Effect, ...]:
        passed_on = handed(self.catalogue)
        return tuple(e for e in self._brought if owed_once(e) and e.id not in passed_on)

    @cached_property
    def first_shares(self) -> tuple[Effect, ...]:
        return tuple(e for e in self._brought if first_share(e))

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
        return tuple(c for c in self.jobs if c.again is not None)

    @cached_property
    def takers(self) -> tuple[Card, ...]:
        return tuple(c for c in self.jobs if c.takes_over)

    @cached_property
    def builds(self) -> tuple[Card, ...]:
        return tuple(c for c in self.catalogue.cards.values() if c.standing is None and any(case.value for case in c.inputs))

    @cached_property
    def measured(self) -> frozenset[StateId]:
        return frozenset(s.id for s in self.catalogue.states.values() if s.measured)


def handed(catalogue: Catalogue) -> set[EffectId]:
    """A card's pays and an answer's cost, which the story asks for."""
    pays = {effect.id for card in catalogue.cards.values() for effect, _ in card.pays}
    answers = [a for q in catalogue.questions.values() for a in (*q.answers, *q.changes, *((q.left,) if q.left else ()))]
    return pays | {effect.id for a in answers for case in a.cost for effect in case.value}


NO_STORE = {HAND_HOURS, StoreId("loads"), StoreId("carry_loads"), StoreId("cart_days")}
"""What a rate names like a store and is hours owed, or room on a cart. Claims (hands/claims.py) and item S1 bring those."""


def fires(effect: Effect) -> bool:
    """It is `once`, or `each` time a card finishes, or for each thing a standing card uses or makes. Any other waits for something
    that no card does, such as a raid or a state's count going up."""
    if set(town_stores(effect)) & NO_STORE or effect.out_of is not None or effect.after is not None:
        return False
    if effect.per is Per.ONCE:
        return True
    if effect.per is Per.EACH:
        return bool(effect.each) and all(isinstance(t, CardTarget) for t in effect.each)
    return effect.per is Per.USED and bool(effect.each) and all(isinstance(t, StoreTarget) for t in effect.each)


def starts(effect: Effect) -> bool:
    """What the town's store holds as its count begins. One with a scope is of some other place's store."""
    return effect.on is On.STORE and effect.op is Do.SET and effect.per is Per.ONCE and effect.scope is None and effect.unit is None


def town_stores(effect: Effect) -> tuple[StoreId, ...]:
    """The town's stores an effect reaches."""
    places = [w.place for w in effect.within if isinstance(w, PlaceTarget)]
    return tuple(t.store for t in effect.reaches if isinstance(t, StoreTarget)
                 and not any((place, t.store) in OWN_STORES for place in places))


def shares_in(share: Effect, rate: Effect) -> bool:
    """A yield by the day multiplies what a rate brings into a store that both reach, where both name the same scope."""
    return (rate.on is On.STORE and rate.op is Do.ADD and bool(set(share.within) & set(rate.within))
            and bool(set(town_stores(share)) & set(town_stores(rate))))


def spoils(effect: Effect) -> bool:
    """A part of what is there, lost by the day or night, or once a season. A season's part of anything but a place's stores, such as
    what some beds bear, is something else."""
    by_season = effect.per is Per.SEASON and bool(town_stores(effect)) and all(isinstance(w, PlaceTarget) for w in effect.within)
    return effect.unit == "fraction" and effect.on in (On.STORE, On.NEED) and (effect.per in (Per.DAY, Per.NIGHT) or by_season)


def signed(effect: Effect) -> Fraction:
    """The amount as what goes into the store, below 0 for out of it."""
    assert isinstance(effect.amount, Fraction)
    return -effect.amount if (effect.op is Do.TAKE) != (effect.on in OUTGOING) else effect.amount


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
