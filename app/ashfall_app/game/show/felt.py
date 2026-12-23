"""The player's own needs that are on (cold, hungry, tired)."""
from collections.abc import Iterator
from fractions import Fraction

from ...design.conditions import Atom, Fact
from ..screen import FeltView
from .desk import Desk


def felt(d: Desk) -> tuple[FeltView, ...]:
    return tuple(_felt(d))


def _felt(d: Desk) -> Iterator[FeltView]:
    for told in (need.told for need in d.catalogue.needs):
        if told and d.facts.holds(told.opens) and d.facts.holds(Atom(Fact.STATE, told.state)):
            cost = d.words.own[f"need_cost:{told.state}"].replace("{pct}", _change(told.times))
            yield FeltView(told.state, d.words.own[f"need:{told.state}"], cost, told.tone)


def _change(times: Fraction) -> str:
    return f"{round((times - 1) * 100):+d}%"
