"""What a trade run costs in points, a point being a root, and what a load of clay is worth toward it: the rates on worth that reach
a card or a store. What the run takes stays the card's own inputs."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction
from math import prod

from ...design.catalogue import Catalogue
from ...design.effects import CardTarget, Do, Effect, On, Per, StateTarget, StoreTarget
from ...design.conditions import Fact
from ...engine.core.ids import CardId, StoreId
from ...engine.core.segments import Segment, value_at
from ...engine.core.units import QUANTITY_SCALE
from ..state import Economy
from ..stores import Town, acts, put

SHARE, OF_FIRST, LOWEST = "fraction_of_base", "share_of_first_load", "lowest"
DAY = 86_400
PRICE = frozenset({(Do.SET, "points"), (Do.ADD, "points"), (Do.ADD, SHARE), (Do.TIMES, None)})
"""The ways a rate on a card's worth bends its price, each by what it does and what it counts."""
WORTH = frozenset({(Do.SET, "points"), (Do.TIMES, None), (Do.ADD, OF_FIRST)})
"""And on a store's: the first load, each after it, and what comes back a day."""
WORTH_SCALE = DAY * 1000
"""A point of worth as a segment keeps it, so that a day's few hundredths of a load come back a whole number each second."""


def of_runs(catalogue: Catalogue) -> tuple[Effect, ...]:
    """Every rate that is read here."""
    def read(e: Effect, kind: type, ways: frozenset[tuple[Do, str | None]]) -> bool:
        return (e.op, e.unit) in ways and any(isinstance(t, kind) for t in e.reaches)

    return tuple(e for e in catalogue.effects.values() if e.on is On.WORTH and (read(e, CardTarget, PRICE) or read(e, StoreTarget, WORTH)))


def price_of(town: Town, card: CardId) -> tuple[Fraction, Fraction] | None:
    """The base and the price of one run. The base is the full price less what is counted off it, never under the lowest, and then
    what is put on flat. Each share is of the base, and the shares are added together. None while no full price holds."""
    rates = [e for e in of_runs(town.plan.catalogue) if CardTarget(card) in e.reaches and acts(town, e)]
    full = next((_amount(e) for e in rates if e.op is Do.SET and e.scope != LOWEST), None)
    if full is None:
        return None
    adds = [e for e in rates if e.op is Do.ADD and e.unit != SHARE]
    counted = sum((_amount(e) * _count(town, e) for e in adds if _is_counted(e)), full)
    floor = max((_amount(e) for e in rates if e.scope == LOWEST), default=counted)
    base = max(counted, floor) + sum(_amount(e) for e in adds if not _is_counted(e))
    shares = sum((_amount(e) * _count(town, e) for e in rates if e.unit == SHARE), Fraction(0))
    shares += sum((_amount(e) - 1 for e in rates if e.op is Do.TIMES), Fraction(0))
    return base, base * (1 + shares)


def worth(town: Town, store: StoreId, loads: int = 0, seconds: int = 0) -> Fraction | None:
    """What a load of the store is worth, after so many more loads are paid now and then so long has passed. None for a store that
    no rate gives a worth."""
    rates = {(e.op, e.unit == OF_FIRST): e for e in of_runs(town.plan.catalogue) if StoreTarget(store) in e.reaches and acts(town, e)}
    first, each, back = rates.get((Do.SET, False)), rates.get((Do.TIMES, False)), rates.get((Do.ADD, True))
    if first is None or each is None:
        return None
    full = int(_amount(first) * WORTH_SCALE)
    rate = int(_amount(back) * _amount(first) * WORTH_SCALE / DAY) if back else 0
    now = town.economy.time
    kept = town.economy.worths.get(store)
    there = value_at(Segment(kept.start, kept.start_value, rate, full), now) if kept else full
    after = Segment(now, int(there * _amount(each) ** loads), rate, full)
    return Fraction(value_at(after, now + seconds), WORTH_SCALE)


def loads_in(town: Town, card: CardId, store: StoreId, taken: int) -> int:
    """The whole loads in so much of a store, in engine units, that a card takes. A load is the rate that is said `per: used`."""
    for e in town.plan.catalogue.effects.values():
        if e.on is On.SHOWN and e.per is Per.USED and CardTarget(card) in e.within and StoreTarget(store) in e.reaches and acts(town, e):
            return taken // int(_amount(e) * QUANTITY_SCALE)
    return 0


def spent_on(town: Town, card: CardId, took: Mapping[StoreId, int], economy: Economy) -> Economy:
    """Each load that the card has just taken leaves the next one worth less."""
    worths = dict(economy.worths)
    for store, taken in took.items():
        if (loads := loads_in(town, card, store, taken)) and (left := worth(town, store, loads=loads)) is not None:
            worths[store] = put(int(left * WORTH_SCALE), economy.time)
    return replace(economy, worths=worths)


def _amount(effect: Effect) -> Fraction:
    assert isinstance(effect.amount, Fraction)
    return effect.amount


def _is_counted(effect: Effect) -> bool:
    return any(isinstance(t, StateTarget) for t in effect.each)


def _count(town: Town, effect: Effect) -> int:
    """How many there are of what it is `for` now. A card is one."""
    found = (town.facts.value((Fact.STATE, str(t.state))) for t in effect.each if isinstance(t, StateTarget))
    return prod(n if isinstance(n, int) else 0 for n in found)
