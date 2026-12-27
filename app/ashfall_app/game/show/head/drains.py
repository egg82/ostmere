"""What takes from a store all the time, one line each, in the order it is fed (SC82)."""
import math
from fractions import Fraction

from ....design.effects import CardTarget, Cause, PersonTarget
from ....design.ids import EffectId
from ....design.parts.town_needs import FiresOut, StoreEmpty
from ....economy.limits.held import draining
from ....economy.needs.town import at_pace, handed
from ....economy.stores import MEALS, amount_in
from ....engine.core.ids import StoreId
from ....engine.core.units import RATE_SCALE
from ...screen import DrainView
from ..desk import Desk
from ..names import called, card_name, filled
from .need import change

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
        out.append(DrainView(name, _named(d, group[0]), any(not line.gets for line in mine), math.floor(takes * RATE_SCALE), True,
                             _costs(d, store, group)))
    return tuple(out)


def _eating(d: Desk) -> tuple[DrainView, ...]:
    eaten = d.at.table.draws(MEALS)
    if not eaten:
        return ()
    out = not amount_in(d.at.town.economy, MEALS) and all(line.gets > line.want for line in d.at.table.lines if line.store == MEALS and line.want < 0)
    return (DrainView(EATING, d.words.own["state:drain_eating"], out, math.floor(eaten * RATE_SCALE), False, _costs(d, MEALS, ())),)


def _named(d: Desk, source: EffectId) -> str:
    match d.catalogue.effects[source].shown_as:
        case Cause(word):
            return filled(d, d.cause(word))
        case PersonTarget(person):
            return called(d, person, d.facts)
        case CardTarget(card=card):
            return card_name(d, card)
        case None:
            return ""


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
