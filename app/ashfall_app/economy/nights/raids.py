"""Raids on the town: when one falls due, what it takes, and what of it waits to be told (EN67 to EN69)."""
import math
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.conditions import Facts
from ...design.effects import Do, Effect, On, PlaceTarget
from ...design.conditions import Fact
from ...design.ids import OutcomeId, PlaceId, StateId
from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..cardlife.odds import roll
from ..changes import shift
from ..limits.raiders import is_gate_count
from ..live import LiveFacts
from ..measures import TOOK_PELTS
from ..plan import town_stores
from ..shares import NONE
from ..state import Economy
from ..stores import MEAT, SHARE_A_CELLAR, Town, acts, amount_in, cellar_room, own_room

A_RAID = 1_000_000
"""RaidState.due_part, once a raid is due."""
TOWN, ROAD = PlaceId("town"), PlaceId("road")
"""ROAD is in RaidState.due_part alone, for all that is raided along it (road.py)."""
GATE_RAIDS = "raids:gate"
"""A tally: the raids on the town that have fallen due this Drift while a rate counts them more or fewer."""
NTH = tuple((OutcomeId(str(n)), 1) for n in range(1, 5))
"""Which of those raids is the one that comes twice, or not at all."""


def raided(town: Town, seen_week: bool, visited: bool, seed: int) -> Economy:
    """This dawn's raids. `visited`: somebody looked in on the day that has ended, and so has seen what stood then."""
    if visited:
        kept = {name: at for name, at in town.economy.tallies.items() if name != TOOK_PELTS}
        town = replace(town, economy=replace(town.economy, tallies=kept))
    parts = _owed(town, seen_week)
    due = [place for place, part in parts.items() if part >= A_RAID]
    road = {place: part for place, part in town.economy.raids.due_part.items() if place == ROAD}
    parts = {**road, **{place: 0 if place in due else part for place, part in parts.items()}}
    town = replace(town, economy=replace(town.economy, raids=replace(town.economy.raids, due_part=parts)))
    if town.facts.value((Fact.STATE, "season")) != "drift":
        kept = {name: n for name, n in town.economy.tallies.items() if name != GATE_RAIDS}
        town = replace(town, economy=replace(town.economy, tallies=kept))
    for place in due:
        town, times = _times(town, seed) if place == TOWN else (town, 1)
        for _ in range(times):
            town = replace(town, economy=_robbed(town, place))
    return town.economy


def _times(town: Town, seed: int) -> tuple[Town, int]:
    """How often the raid that is due comes. In a Drift with more of them, a seeded one comes that many times more. With fewer, as
    many different ones as that, each seeded, don't come."""
    more = sum(r.amount * (-1 if r.op is Do.TAKE else 1) for r in town.plan.raiding
               if is_gate_count(r) and isinstance(r.amount, Fraction) and acts(town, r))
    if not more:
        return town, 1
    n = town.economy.tallies.get(GATE_RAIDS, 0) + 1
    town = replace(town, economy=replace(town.economy, tallies={**town.economy.tallies, GATE_RAIDS: n}))
    return town, max(0, 1 + int(more)) if str(n) in _picked(seed, max(1, -int(more))) else 1


def _picked(seed: int, count: int) -> set[str]:
    """So many different ones of NTH. The first is the same whatever the count."""
    left, picked = NTH, set[str]()
    for nth in range(min(count, len(NTH))):
        one = roll(seed, CardId(GATE_RAIDS), nth, left)
        picked.add(one)
        left = tuple(x for x in left if x[0] != one)
    return picked


def coming(town: Town) -> tuple[Fraction, Mapping[StoreId, int]] | None:
    """While raids on the town are falling due: the nights from one to the next, and what one tonight would take."""
    for rate in town.plan.raiding:
        if rate.on is On.TIME and _place(rate) == TOWN and acts(town, rate):
            assert isinstance(rate.amount, Fraction)
            return rate.amount, _takes(town, TOWN, _with_pelts(town, False))
    return None


def _owed(town: Town, seen_week: bool) -> dict[PlaceId, int]:
    """Nights count from the first dawn that finds the rate holding, and a night past a week unseen counts for nothing. A part is
    rounded up, so that so many nights always come to a whole raid."""
    owed = dict[PlaceId, int]()
    for rate in town.plan.raiding:
        if rate.on is not On.TIME or not acts(town, rate):
            continue
        assert isinstance(rate.amount, Fraction)
        place, was = _place(rate), town.economy.raids.due_part.get(_place(rate))
        owed[place] = 0 if was is None else was + (math.ceil(A_RAID / rate.amount) if seen_week else 0)
    return owed


def _place(rate: Effect) -> PlaceId:
    return next((t.place for t in rate.within if isinstance(t, PlaceTarget)), TOWN)


def _robbed(town: Town, place: PlaceId) -> Economy:
    """One raid. Where it finds nothing on the rack, it takes what the rates that wait for TOOK_PELTS say, if one of them holds."""
    lost = _takes(town, place, _with_pelts(town, False))
    if lost:
        raids = town.economy.raids
        untold = (*raids.untold, *((place, store, n) for store, n in lost.items()))
        return replace(without(town, lost), raids=replace(raids, untold=untold, last=town.economy.time))
    facts = _with_pelts(town, True)
    acting = [{r.id for r in town.plan.raiding if acts(replace(town, facts=f), r)} for f in (_with_pelts(town, False), facts)]
    if cellar_room(town, MEAT) <= 0 or acting[0] == acting[1]:
        return town.economy
    economy = without(town, _takes(town, place, facts))
    return replace(economy, tallies={**economy.tallies, TOOK_PELTS: economy.time})


def _with_pelts(town: Town, took: bool) -> Facts:
    facts = LiveFacts(town.plan, town.facts)
    facts.count({StateId(TOOK_PELTS): took})
    return facts


def _takes(town: Town, place: PlaceId, facts: Facts) -> Mapping[StoreId, int]:
    """What one raid gets away with: the largest that a rate sets and what others add, less the share that is saved, and then no more
    than is there to take. Whole things only, and none of what there is nothing of."""
    now = replace(town, facts=facts)
    set_to, more, kept = dict[StoreId, Fraction](), dict[StoreId, Fraction](), dict[StoreId, Fraction]()
    for rate in (r for r in town.plan.raiding if r.on is On.NEED and _place(r) == place and acts(now, r)):
        assert isinstance(rate.amount, Fraction)
        for store in town_stores(rate):
            if rate.unit == "fraction":
                kept[store] = kept.get(store, Fraction(1)) * (1 - rate.amount)
            elif rate.op is Do.SET:
                set_to[store] = max(set_to.get(store, NONE), rate.amount)
            else:
                more[store] = more.get(store, NONE) + rate.amount
    whole = {store: (set_to.get(store, NONE) + more.get(store, NONE)) * kept.get(store, Fraction(1)) for store in sorted({*set_to, *more})}
    lost = {store: min(int(n), in_reach(town, store) // QUANTITY_SCALE) * QUANTITY_SCALE for store, n in whole.items()}
    return {store: n for store, n in lost.items() if n > 0}


def in_reach(town: Town, store: StoreId) -> int:
    """All but what lies in the cellar."""
    there = amount_in(town.economy, store)
    if store not in SHARE_A_CELLAR:
        return there
    over = max(0, there - int(own_room(town, store) * QUANTITY_SCALE))
    return there - min(over, int(cellar_room(town, store) * QUANTITY_SCALE))


def without(town: Town, lost: Mapping[StoreId, int]) -> Economy:
    for store, n in lost.items():
        town = replace(town, economy=shift(town, store, -n))
    return town.economy
