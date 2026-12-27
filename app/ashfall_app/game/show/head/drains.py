"""What takes from a store all the time, one line each, in the order it is fed (SC82)."""
import math
from fractions import Fraction

from ....design.ids import EffectId
from ....design.parts.town_needs import FiresOut, StoreEmpty
from ....economy.limits.held import draining
from ....economy.needs.town import at_pace, handed
from ....economy.stores import MEALS, amount_in
from ....engine.core.ids import StoreId
from ....engine.core.units import RATE_SCALE
from ...screen import DrainView
from ..desk import Desk
from .need import change
from .store import cause



EATING = "eating"


def drains(d: Desk, store: StoreId) -> tuple[DrainView, ...]:
    if store == MEALS:
        return _eating(d)
    effects, holds = d.catalogue.effects, d.facts.holds
    lines = [line for line in d.at.table.lines if line.store == store and line.want < 0]
    out = list[DrainView]()
    for name in draining(d.at.town, store):
        group = tuple(one for one in (name, *d.at.town.plan.beside.get(name, ())) if holds(effects[one].when))
        mine = [line for line in lines if str(line.source) in group]
        takes = -sum((line.want for line in mine), Fraction(0))
        out.append(DrainView(name, cause(d, str(group[0])) or None, any(not line.gets for line in mine), math.floor(takes * RATE_SCALE), True,
                             _costs(d, store, group)))
    return tuple(out)


def _eating(d: Desk) -> tuple[DrainView, ...]:
    eaten = d.at.table.draws(MEALS)
    if not eaten:
        return ()
    out = not amount_in(d.at.town.economy, MEALS) and all(line.gets > line.want for line in d.at.table.lines if line.store == MEALS and line.want < 0)
    return (DrainView(EATING, None, out, math.floor(eaten * RATE_SCALE), False, _costs(d, MEALS, ())),)


def _costs(d: Desk, store: StoreId, group: tuple[EffectId, ...]) -> str | None:
    """The town's need that this one going out brings, with what that costs."""
    if not handed(d.at.town):
        return None
    for need in d.catalogue.town_needs:
        for entry in need.on:
            match entry.brought:
                case FiresOut(of=of) if set(of) & set(group):
                    pass
                case StoreEmpty(empty) if empty == store == MEALS:
                    pass
                case _:
                    continue
            cost = d.words.own["need_cost:need_slows"].replace("{pct}", change(at_pace(entry.slows)))
            return f"{d.words.own[f'need:{need.id}']}: {cost}"
    return None
