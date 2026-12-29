"""What turns a raid away on the road: a place's own guard, the iron pins, and the guards of the whole road (EN67, EN142, EN160)."""
from dataclasses import replace
from fractions import Fraction

from ...design.conditions import Fact
from ...design.ids import StateId
from ..limits.raiders import LINE, is_guard, is_line_guard, is_pins
from ..shares import NONE
from ..state import Economy
from ..stores import Town, acts
from .places import LEGS, Leg, worth

GUARD = "guard:"
"""A tally by state: 1 for a guard that stands and brought its own turn with it, 0 for one that was moved after it had used it (EN142)."""
TURNED = "raids:turned:"
"""A tally by place: the whole road's guards turned a raid away there in this paid period, and the others pass it by."""
PINS = "pins:"
"""A tally by place: the raids that the pins there still turn away in this paid period. At 0 the others pass it by."""
PINNED = "pins"
"""The pins, among what stands at a place."""
LINE_GUARD = StateId("guard_line")
"""The whole road's guard."""


def _standing(town: Town) -> frozenset[StateId]:
    if not any(is_guard(r) and acts(town, r) for r in town.plan.raiding):
        return frozenset()
    return frozenset(leg.guard for leg in LEGS if leg.guard and town.facts.value((Fact.STATE, leg.guard)) not in (None, "none"))


def posted(town: Town) -> Town:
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


def guarded(town: Town, leg: Leg) -> bool:
    """Something stands there that was not moved after its turn was used."""
    return leg.guard is not None and bool(town.economy.tallies.get(GUARD + leg.guard))


def pinned(town: Town, leg: Leg) -> bool:
    return bool(town.economy.tallies.get(PINS + leg.place))


def passed_by(town: Town, leg: Leg) -> bool:
    """Something there has turned a raid away, which keeps the others off until the paid period ends."""
    tallies = town.economy.tallies
    return guarded(town, leg) and leg.guard in town.economy.raids.spent_guards or TURNED + leg.place in tallies or tallies.get(PINS + leg.place) == 0


def pins_down(town: Town) -> Economy:
    """The pins go down as they are made, and again as each payment is, and then stay there. Asked at every instant, so what stands in
    the stores later doesn't say where."""
    turns = [r.amount for r in town.plan.raiding if is_pins(r) and isinstance(r.amount, Fraction) and acts(town, r)]
    if not turns or any(name.startswith(PINS) for name in town.economy.tallies):
        return town.economy
    now, road = posted(town), [leg for leg in LEGS if leg.within == LINE]
    bare = [leg for leg in road if not guarded(now, leg) and not passed_by(now, leg)]
    leg = max(bare or road, key=lambda leg: worth(now, leg))
    return replace(town.economy, tallies={**town.economy.tallies, PINS + leg.place: int(max(turns))})


def turned_by_line(town: Town) -> Fraction:
    """How many the guards of the whole road turn away in a paid period, used up or not."""
    return max([r.amount for r in town.plan.raiding if is_line_guard(r) and isinstance(r.amount, Fraction) and acts(town, r)], default=NONE)


def patrolled(town: Town, leg: Leg) -> bool:
    """The guards of the whole road have a turn left, which they use where nothing at the place itself does. The larder is not on the road."""
    return leg.within == LINE and not guarded(town, leg) and not pinned(town, leg) and line_turns_left(town)


def line_turns_left(town: Town) -> bool:
    return sum(name.startswith(TURNED) for name in town.economy.tallies) < turned_by_line(town)
