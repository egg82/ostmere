"""What turns a raid away on the road: a place's own guard, and those of the whole road (EN67, EN142)."""
from dataclasses import replace
from fractions import Fraction

from ...design.conditions import Fact
from ...design.ids import StateId
from ..limits.raiders import LINE, is_guard, is_line_guard
from ..shares import NONE
from ..stores import Town, acts
from .places import LEGS, Leg

GUARD = "guard:"
"""A tally by state: 1 for a guard that stands and brought its own turn with it, 0 for one that was moved after it had used it (EN142)."""
TURNED = "raids:turned:"
"""A tally by place: the whole road's guards turned a raid away there in this paid period, and the others pass it by."""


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


def patrolled(town: Town, leg: Leg) -> bool:
    """The guards of the whole road have a turn left, which they use where nothing guards the place itself. The larder is not on the road."""
    turns = max([r.amount for r in town.plan.raiding if is_line_guard(r) and isinstance(r.amount, Fraction) and acts(town, r)], default=NONE)
    return leg.within == LINE and not guarded(town, leg) and sum(name.startswith(TURNED) for name in town.economy.tallies) < turns
