"""What takes from a store all the time, one line each, in the order it is fed (SC82)."""
import math
from fractions import Fraction

from ....economy.limits.held import draining
from ....economy.stores import MEALS, amount_in
from ....engine.core.ids import StoreId
from ....engine.core.units import RATE_SCALE
from ...screen import EATING, DrainView
from ..desk import Desk
from .store import cause


def drains(d: Desk, store: StoreId) -> tuple[DrainView, ...]:
    if store == MEALS:
        return _eating(d)
    effects, holds = d.catalogue.effects, d.facts.holds
    lines = [line for line in d.at.table.lines if line.store == store and line.want < 0]
    out = list[DrainView]()
    for name in draining(d.at.town, store):
        group = tuple(one for one in (name, *d.at.town.plan.beside.get(name, ())) if holds(effects[one].when))
        mine = [line for line in lines if str(line.source) in group]
        takes, row = -sum((line.want for line in mine), Fraction(0)), cause(d, str(group[0])) or None
        if row is None and not takes:   # nothing to call it and nothing taken: no line (985)
            continue
        out.append(DrainView(name, row, any(not line.gets for line in mine), math.floor(takes * RATE_SCALE), True))
    return tuple(out)


def _eating(d: Desk) -> tuple[DrainView, ...]:
    eaten = d.at.table.draws(MEALS)
    if not eaten:
        return ()
    out = not amount_in(d.at.town.economy, MEALS) and all(line.gets > line.want for line in d.at.table.lines if line.store == MEALS and line.want < 0)
    return (DrainView(EATING, None, out, math.floor(eaten * RATE_SCALE), False),)
