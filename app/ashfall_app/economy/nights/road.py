"""Raids on the road to the post: how many a season brings, and when one falls due (EN69, EN140)."""
import math
from dataclasses import replace
from fractions import Fraction

from ...design.effects import Do, Flow
from ..limits.raiders import counts_raids
from ..shares import NONE
from ..state import Economy
from ..stores import Town, acts
from .raids import A_RAID, ROAD

TENTH_DAY = 9
"""Dawns from the day a season turned to its tenth day, the first of the periods that guards and raids are paid for."""
WEEK = 7
"""Dawns in every later one."""


def on_road(town: Town, seen_week: bool, first_days: bool) -> Economy:
    """This dawn's raid on the road."""
    raids, count = town.economy.raids, _a_period(town)
    if count is None:
        return town.economy
    was = raids.due_part.get(ROAD)
    part = 0 if was is None else was + (math.ceil(A_RAID * count / (TENTH_DAY if first_days else WEEK)) if seen_week else 0)
    due = {**raids.due_part, ROAD: part % A_RAID}
    return replace(town.economy, raids=replace(raids, due_part=due))


def _a_period(town: Town) -> Fraction | None:
    """The raids that each paid period of this season brings. None where there is no road to raid."""
    acting = [r for r in town.plan.raiding if counts_raids(r) and acts(town, r)]
    if not acting:
        return None
    wolves, line = NONE, NONE
    for rate in acting:
        assert isinstance(rate.amount, Fraction)
        if rate.within == (Flow.LONE_WOLVES,):
            wolves += rate.amount / 100 * (-1 if rate.op is Do.TAKE else 1)
        elif rate.op is Do.ADD:
            line += rate.amount
    return max([r.amount for r in acting if r.op is Do.SET and isinstance(r.amount, Fraction)], default=NONE) + line + max(NONE, wolves)
