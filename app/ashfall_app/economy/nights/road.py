"""Raids on the road to the post: when one falls due, where it goes and what turns it away (EN67, EN69, EN140 to EN142)."""
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ...design.conditions import Fact
from ...design.effects import Do, Effect, Flow, PlaceTarget, StoreTarget
from ...design.ids import PlaceId, StateId
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..limits.raiders import FLATS, LARDER, LINE, counts_raids, is_cart_share, is_guard, is_line_guard, is_most, is_worth
from ..shares import NONE
from ..state import Economy
from ..stores import Town, acts
from .counted import CARTS_ROBBED
from .raids import A_RAID, ROAD, in_reach, without

TENTH_DAY = 9
"""Dawns from the day a season turned to its tenth day, the first of the periods that guards and raids are paid for."""
WEEK = 7
"""Dawns in every later one."""


GUARD = "guard:"
"""A tally by state: 1 for a guard that stands and brought its own turn with it, 0 for one that was moved after it had used it (EN142)."""
TURNED = "raids:turned:"
"""A tally by place: the whole road's guards turned a raid away there in this paid period, and the others pass it by."""
LINE_LEFT = "raids:line"
"""A tally, from the first raid that the line itself brings: millionths of a raid that it still can in that paid period, and OVER once
the period has ended."""
OVER = -1
PAST_ALREADY = 2
"""Raids of the Drift that the line's guards are first set in, before they are (ii-5/r_line_raids_drift)."""


@dataclass(frozen=True)
class Leg:
    """Somewhere on the road's list that a raid can go. The larder is on it from the start."""

    place: PlaceId
    within: PlaceTarget
    store: StoreId
    guard: StateId | None


LEGS = (Leg(PlaceId("food"), LINE, StoreId("meals"), StateId("guard_food")), Leg(PlaceId("wood"), LINE, StoreId("charwood"), StateId("guard_wood")),
        Leg(PlaceId("larder"), LARDER, StoreId("meals"), None))
"""In the list's order. The names are `raid_took`'s values."""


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
    town = _posted(replace(town, economy=replace(town.economy, raids=replace(raids, due_part={**raids.due_part, ROAD: part % A_RAID}))))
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
    """None where there is nothing for one to take."""
    store: StoreId | None
    takes: int
    """In engine units. None of it where the raid would be turned away, or can't get in."""
    guards: Mapping[PlaceId, str | None]
    """What guards each place on the list, by its answer. None for nothing, or for a guard that was moved after its turn was used."""


def ahead(town: Town) -> Ahead | None:
    """None while no raids come to the road."""
    if _a_period(town) is None:
        return None
    town = _posted(town)
    leg = _where(town)
    guards = {at.place: str(town.facts.value((Fact.STATE, at.guard))) if at.guard and _guarded(town, at) else None for at in LEGS}
    return Ahead(leg and leg.place, leg and leg.store, _takes(town, leg) if leg else 0, guards)


def rested(economy: Economy) -> Economy:
    """A paid period has ended (EN140), so every guard that stands on into the next has its turn again."""
    tallies = {name: OVER if name == LINE_LEFT else n for name, n in economy.tallies.items() if not name.startswith((GUARD, TURNED))}
    return replace(economy, tallies=tallies, raids=replace(economy.raids, spent_guards=frozenset()))


def _standing(town: Town) -> frozenset[StateId]:
    if not any(is_guard(r) and acts(town, r) for r in town.plan.raiding):
        return frozenset()
    return frozenset(leg.guard for leg in LEGS if leg.guard and town.facts.value((Fact.STATE, leg.guard)) not in (None, "none"))


def _posted(town: Town) -> Town:
    """The guards as they stand now. One that is new where another has gone that had used its turn is that one, moved."""
    economy, guards = town.economy, _standing(town)
    known = {StateId(name[len(GUARD):]): n for name, n in economy.tallies.items() if name.startswith(GUARD)}
    spent = economy.raids.spent_guards
    gone = [g for g in sorted(known) if g not in guards and (g in spent or not known[g])]
    now = {g: n for g, n in known.items() if g in guards}
    for guard in sorted(guards - known.keys()):
        now[guard] = 0 if gone else 1
        spent = spent - {gone.pop()} if gone else spent
    if now == known:
        return town
    kept = {name: n for name, n in economy.tallies.items() if not name.startswith(GUARD)}
    tallies = {**kept, **{GUARD + g: n for g, n in now.items()}}
    return replace(town, economy=replace(economy, tallies=tallies, raids=replace(economy.raids, spent_guards=spent)))


def _guarded(town: Town, leg: Leg) -> bool:
    """Something stands there that was not moved after its turn was used."""
    return leg.guard is not None and bool(town.economy.tallies.get(GUARD + leg.guard))


def _patrolled(town: Town, leg: Leg) -> bool:
    """The guards of the whole road have a turn left, which they use where nothing guards the place itself. The larder is not on the road."""
    turns = max([r.amount for r in town.plan.raiding if is_line_guard(r) and isinstance(r.amount, Fraction) and acts(town, r)], default=NONE)
    return leg.within == LINE and not _guarded(town, leg) and sum(name.startswith(TURNED) for name in town.economy.tallies) < turns


def _raided(town: Town) -> Economy:
    leg, raids = _where(town), town.economy.raids
    if leg is None:
        return town.economy
    lost, tallies = _takes(town, leg), town.economy.tallies
    if _patrolled(town, leg):
        tallies = {**tallies, TURNED + leg.place: 1}
    elif lost and leg.within == LINE and town.facts.value((Fact.SEEN, "carried_up")):
        tallies = {**tallies, CARTS_ROBBED: tallies.get(CARTS_ROBBED, 0) + 1}
    town = replace(town, economy=replace(town.economy, tallies=tallies))
    spent = raids.spent_guards | {leg.guard} if leg.guard and _guarded(town, leg) else raids.spent_guards
    untold = (*raids.untold, (leg.place, leg.store if lost else None, lost))
    economy = without(town, {leg.store: lost}) if lost else town.economy
    return replace(economy, raids=replace(raids, spent_guards=spent, untold=untold, last=economy.time))


def _takes(town: Town, leg: Leg) -> int:
    """Nothing where it is turned away, nor from the larder before raiders have a way in (EN141)."""
    if _guarded(town, leg) or _patrolled(town, leg) or leg.within == LARDER and not _set_to(town, is_most, leg):
        return 0
    return min(int(_set_to(town, is_most, None)), _there(town, leg)) * QUANTITY_SCALE


def _where(town: Town) -> Leg | None:
    """Where the raiders would get away with most: the worth of a place times the share of a full raid that is there, and of equal ones the
    first on the list. A guard that has turned one away keeps the others off until its paid period ends. None where nothing is worth it."""
    most = _set_to(town, is_most, None)
    worth = {leg: _set_to(town, is_worth, leg) * min(most, _there(town, leg)) for leg in LEGS
             if not (_guarded(town, leg) and leg.guard in town.economy.raids.spent_guards) and TURNED + leg.place not in town.economy.tallies}
    best = max(worth, key=lambda leg: worth[leg], default=None)
    return best if best and worth[best] > 0 else None


def _set_to(town: Town, of: Callable[[Effect], bool], leg: Leg | None) -> Fraction:
    """The largest that a rate of the kind sets, for one place on the list or for the whole road."""
    return max([r.amount for r in town.plan.raiding if of(r) and isinstance(r.amount, Fraction)
                and (r.within == () if leg is None else r.within == (leg.within,) and (r.unit == "fraction" or StoreTarget(leg.store) in r.reaches))
                and acts(town, r)], default=NONE)


def _there(town: Town, leg: Leg) -> int:
    """The whole loads that raiders can reach there. A load of food is one meal (EN141). On the line that is a part of what is on the
    cart they stop, and all of it until the sheets say which carts run. No rate says how much sets out, so it holds what the store does."""
    share = _set_to(town, is_most, leg) if leg.within == LARDER else _set_to(town, is_cart_share, None)
    return int(in_reach(town, leg.store) * (share or 1)) // QUANTITY_SCALE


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
