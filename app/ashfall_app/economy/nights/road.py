"""Raids on the road to the post: when one falls due, where it goes and what turns it away (EN67, EN69, EN140 to EN142)."""
import math
from collections.abc import Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ...design.conditions import Fact
from ...design.effects import Do, Flow
from ...design.ids import PlaceId
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..limits.raiders import FLATS, LARDER, LINE, counts_raids, is_most
from ..shares import NONE
from ..state import Economy
from ..stores import Town, acts
from .counted import CARTS_ROBBED, FUEL_ROBBED
from .first import AT_BEND, BEND, COME, bound, come
from .guards import GUARD, LINE_GUARD, PINNED, PINS, TURNED, guarded, line_turns_left, passed_by, patrolled, pinned, posted
from .post import robbed
from .places import FOOD, LEGS, Leg, fuel, full, set_to, worth
from .raids import A_RAID, ROAD, without

TENTH_DAY = 9
"""Dawns from the day a season turned to its tenth day, the first of the periods that guards and raids are paid for."""
WEEK = 7
"""Dawns in every later one."""
LINE_LEFT = "raids:line"
"""A tally, from the first raid that the line itself brings: millionths of a raid that it still can in that paid period, and OVER once
the period has ended."""
OVER = -1
PAST_ALREADY = 2
"""Raids of the Drift that the line's guards are first set in, before they are (ii-5/r_line_raids_drift)."""


def on_road(town: Town, seen_week: bool, first_days: bool) -> Economy:
    """This dawn's raid on the road."""
    counts = _a_period(town)
    if counts is None:
        return town.economy
    town, was, days = _begun(town, counts[0]), town.economy.raids.due_part.get(ROAD), TENTH_DAY if first_days else WEEK
    line, wolves = (0 if was is None or not seen_week else math.ceil(A_RAID * count / days) for count in counts)
    if (left := town.economy.tallies.get(LINE_LEFT, OVER)) != OVER:
        line = min(line, left)
        town = replace(town, economy=replace(town.economy, tallies={**town.economy.tallies, LINE_LEFT: left - line}))
    part, raids = (was or 0) + line + wolves, town.economy.raids
    town = posted(replace(town, economy=replace(town.economy, raids=replace(raids, due_part={**raids.due_part, ROAD: part % A_RAID}))))
    return _raided(town) if part >= A_RAID else town.economy


def _begun(town: Town, line: Fraction) -> Town:
    """The first dawn with raids on the line itself. Where they begin in a Drift, two of that period's are past already."""
    if LINE_LEFT in town.economy.tallies or not line:
        return town
    left = int((line - PAST_ALREADY) * A_RAID) if town.facts.value((Fact.STATE, "season")) == "drift" else OVER
    return replace(town, economy=replace(town.economy, tallies={**town.economy.tallies, LINE_LEFT: left}))


@dataclass(frozen=True)
class Ahead:
    """The next raid on the road, if nothing changes before it."""

    place: PlaceId | None
    """BEND and CAMP (first.py) are places too. None where there is nothing for one to take."""
    takes: Mapping[StoreId, int]
    """In engine units. Nothing where the raid would be turned away, or can't get in."""
    guards: Mapping[PlaceId, str | None]
    """What guards each place on the list, by its answer. None for nothing, or for a guard that was moved after its turn was used."""
    pins: PlaceId | None = None
    """The leg that the iron pins are on, whether or not they have turned one away since they were put there."""
    standing: tuple[str, ...] = ()
    """What stands at the place this raid would go for and still has a turn: its own guard's answer, PINNED, and the whole road's."""
    turned: bool = False
    """Something there turns it away."""
    fuel: bool = False
    """It goes for the cart going out, which carries fuel and not food."""


def ahead(town: Town) -> Ahead | None:
    """None while no raids come to the road."""
    if _a_period(town) is None:
        return None
    town = posted(town)
    place, takes = _next(town)
    guards = {at.place: str(town.facts.value((Fact.STATE, at.guard))) if at.guard and guarded(town, at) else None for at in LEGS}
    leg = next((leg for leg in LEGS if leg.place == place), None)
    return Ahead(place, takes, guards,
                 next((at.place for at in LEGS if PINS + at.place in town.economy.tallies), None),
                 _standing_at(town, leg) if leg else (), leg is not None and _stopped(town, leg), leg == FOOD and bool(fuel(town)))


def _standing_at(town: Town, leg: Leg) -> tuple[str, ...]:
    own = guarded(town, leg) and leg.guard not in town.economy.raids.spent_guards
    line = leg.within == LINE and line_turns_left(town)
    return (*((str(town.facts.value((Fact.STATE, leg.guard))),) if leg.guard and own else ()), *((PINNED,) if pinned(town, leg) else ()),
            *((str(town.facts.value((Fact.STATE, LINE_GUARD))),) if line else ()))


def rested(economy: Economy) -> Economy:
    """A paid period has ended (EN140), so every guard that stands on into the next has its turn again, and the pins
    are put down anew."""
    tallies = {name: OVER if name == LINE_LEFT else n for name, n in economy.tallies.items() if not name.startswith((GUARD, TURNED, PINS, COME, AT_BEND))}
    return replace(economy, tallies=tallies, raids=replace(economy.raids, spent_guards=frozenset()))


def _raided(town: Town) -> Economy:
    place, lost = _next(town)
    town = replace(town, economy=come(town, place))
    if place == BEND and lost:
        return _told(replace(town, economy=_carts(town)), FOOD.place, lost)
    leg = next((leg for leg in LEGS if leg.place == place), None)
    return _at(town, leg, lost) if leg else town.economy


def _next(town: Town) -> tuple[PlaceId | None, Mapping[StoreId, int]]:
    """Where the next raid goes and what it gets away with there. At the bend that is what a cart of food has on it, and at the camp
    nothing of the town's (EN160)."""
    place = bound(town)
    if place is None:
        leg = _where(town)
        return (leg.place, _takes(town, leg)) if leg else (None, {})
    return place, _loads(town, FOOD) if place == BEND else {}


def _at(town: Town, leg: Leg, lost: Mapping[StoreId, int]) -> Economy:
    """One that went by the worths. Where it finds no way in, nobody hears of it."""
    if not lost and not _stopped(town, leg):
        return town.economy
    raids, tallies = town.economy.raids, town.economy.tallies
    if pinned(town, leg) and not guarded(town, leg):
        tallies = {**tallies, PINS + leg.place: tallies[PINS + leg.place] - 1}
    elif patrolled(town, leg):
        tallies = {**tallies, TURNED + leg.place: 1}
    elif lost and leg.within == LINE:
        tallies = _carts(town).tallies
    if lost and leg == FOOD and fuel(town):
        tallies = {**tallies, FUEL_ROBBED: tallies.get(FUEL_ROBBED, 0) + 1}
        return _heard(replace(town, economy=replace(robbed(town.economy, sum(lost.values())), tallies=tallies)), leg.place, lost)
    spent = raids.spent_guards | {leg.guard} if leg.guard and guarded(town, leg) else raids.spent_guards
    return _told(replace(town, economy=replace(town.economy, tallies=tallies, raids=replace(raids, spent_guards=spent))), leg.place, lost)


def _told(town: Town, place: PlaceId, lost: Mapping[StoreId, int]) -> Economy:
    """What went is gone from the stores, and waits to be told."""
    return _heard(replace(town, economy=without(town, lost)), place, lost)


def _heard(town: Town, place: PlaceId, lost: Mapping[StoreId, int]) -> Economy:
    raids = town.economy.raids
    untold = (*raids.untold, (place, *next(iter(lost.items()), (None, 0))))
    return replace(town.economy, raids=replace(raids, untold=untold, last=town.economy.time))


def _carts(town: Town) -> Economy:
    """One more cart is robbed, which counts from `carried_up`."""
    tallies = town.economy.tallies
    if not town.facts.value((Fact.SEEN, "carried_up")):
        return town.economy
    return replace(town.economy, tallies={**tallies, CARTS_ROBBED: tallies.get(CARTS_ROBBED, 0) + 1})


def _takes(town: Town, leg: Leg) -> Mapping[StoreId, int]:
    """Nothing where it is turned away, nor from the larder before raiders have a way in (EN141)."""
    if _stopped(town, leg) or leg.within == LARDER and not set_to(town, is_most, leg):
        return {}
    if leg == FOOD and (cart := fuel(town)):
        return {store: n for store, n in cart.items() if n}
    return _loads(town, leg)


def _stopped(town: Town, leg: Leg) -> bool:
    return guarded(town, leg) or pinned(town, leg) or patrolled(town, leg)


def _loads(town: Town, leg: Leg) -> Mapping[StoreId, int]:
    return {store: n * QUANTITY_SCALE for store, n in full(town, leg).items()}


def _where(town: Town) -> Leg | None:
    """Where the raiders would get away with most: the worth of a place times the share of a full raid that is there, and of equal ones the
    first on the list. None where nothing is worth it."""
    found = {leg: worth(town, leg) for leg in LEGS if not passed_by(town, leg)}
    best = max(found, key=lambda leg: found[leg], default=None)
    return best if best and found[best] > 0 else None


def _a_period(town: Town) -> tuple[Fraction, Fraction] | None:
    """The raids that each paid period of this season brings: the line's own, and the lone wolves'. None where there is no road to raid."""
    acting = [r for r in town.plan.raiding if counts_raids(r) and acts(town, r)]
    if not acting:
        return None
    wolves, line = NONE, NONE
    every_leg = any(r.op is Do.SET and not r.within for r in acting)
    for rate in acting:
        assert isinstance(rate.amount, Fraction)
        if rate.within == (Flow.LONE_WOLVES,):
            wolves += rate.amount / 100 * (-1 if rate.op is Do.TAKE else 1)
        elif rate.op is Do.ADD and (every_leg or rate.within != (FLATS,)):
            line += rate.amount
    return max([r.amount for r in acting if r.op is Do.SET and isinstance(r.amount, Fraction)], default=NONE) + line, max(NONE, wolves)
