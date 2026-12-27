"""The town's needs (needs.jsonl; EN56 and format.md, "Standing cards"): which of them are on, and how much slower everybody works by them.
What brought each on is written down as the town settles, so an hour's work goes by the save alone."""
from collections.abc import Callable, Mapping
from fractions import Fraction

from ...design.ids import StateId
from ...design.parts.town_needs import FiresOut, NeedOn, StoreEmpty, TownNeed, WorkedOut
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..shares import NONE, WHOLE, Table
from ..stores import Town, amount_in, cap, open_backings

NEED = "need:"
"""A tally for each entry of a need's `on` that is met, by the need's id and the entry's place. Of an empty store it is the amount that ends
it, and 1 of what ends by itself."""
LEFT = "left_in:"
"""A tally by the id of a need that is `worked`: what the town has left in it, as a part of all that it can have. Absent while that is all of it."""
RESTED = QUANTITY_SCALE
"""All of it."""
MOST = Fraction(50)
"""Percent, whatever is on."""


def handed(town: Town) -> bool:
    """The stretch that is handed over has ended, and the stores of its needs are left behind (game/handover/move.py)."""
    made = town.plan.catalogue
    if not made.town_needs or any(need.store in town.economy.stores for need in made.needs):
        return False
    ended = {row.stretch for row in made.carried}
    return all(town.facts.holds(stretch.ends) for stretch in made.stretches if stretch.id in ended)


def slower(town: Town) -> Fraction:
    """The percent that all the needs of now come to."""
    return min(MOST, sum((entry.slows for _, entry in on(town)), NONE))


def at_pace(slows: Fraction) -> Fraction:
    return WHOLE - slows / 100


def on(town: Town) -> tuple[tuple[TownNeed, NeedOn], ...]:
    """Each need that is on with the entry that counts, in the sheet's order."""
    return tuple((need, entry) for need in _needs(town) if (entry := _counts(town, need)))


def felt(town: Town) -> frozenset[StateId]:
    return frozenset(StateId(need.id) for need, _ in on(town))


def fires_out(table: Table, of: tuple[str, ...]) -> int:
    """How many of the fires have nothing to burn."""
    return len({line.source for line in table.lines if line.want < 0 and not line.gets}.intersection(of))


def counting(town: Town) -> tuple[NeedOn, ...]:
    """Of each need that is on, the entry that counts."""
    return tuple(on for need in _needs(town) if (on := _counts(town, need)))


def met(town: Town, table: Table, hour: Callable[[StoreId], int]) -> dict[str, int]:
    """The tallies from here on. `hour` is what is eaten of a store in an hour, or the whole store if that is less."""
    out: dict[str, int] = {}
    for need in _needs(town):
        for at, on in enumerate(need.on):
            if town.facts.holds(on.when) and (ends := _met(town, table, need, on, town.economy.tallies.get(_name(need, at)), hour)):
                out[_name(need, at)] = ends
    return out


def has_left(town: Town, need: TownNeed) -> int:
    return town.economy.tallies.get(LEFT + need.id, RESTED)


def worked_out(town: Town) -> tuple[tuple[TownNeed, WorkedOut], ...]:
    return tuple((need, on.brought) for need in _needs(town) for on in need.on if isinstance(on.brought, WorkedOut) and town.facts.holds(on.when))


def turns(town: Town) -> list[tuple[StoreId, int]]:
    """As measures.Turn. That a store is empty, and that a fire has its wood again, are events already."""
    return [(on.brought.store, town.economy.tallies[name]) for need in _needs(town) for at, on in enumerate(need.on)
            if isinstance(on.brought, StoreEmpty) and (name := _name(need, at)) in town.economy.tallies]


def but_for(tallies: Mapping[str, int]) -> dict[str, int]:
    return {name: n for name, n in tallies.items() if not name.startswith(NEED)}


def _needs(town: Town) -> tuple[TownNeed, ...]:
    return town.plan.catalogue.town_needs if handed(town) else ()


def _name(need: TownNeed, at: int) -> str:
    return f"{NEED}{need.id}:{at}"


def _counts(town: Town, need: TownNeed) -> NeedOn | None:
    return next((need.on[at] for at in reversed(range(len(need.on))) if _name(need, at) in town.economy.tallies), None)


def _met(town: Town, table: Table, need: TownNeed, on: NeedOn, ends: int | None, hour: Callable[[StoreId], int]) -> int:
    """What its tally is to be, 0 for none."""
    match on.brought:
        case FiresOut(count, of):
            return int(fires_out(table, of) >= count)
        case StoreEmpty(store):
            return _empty(town, store, ends, hour)
        case WorkedOut():
            left = has_left(town, need)
            return int(left == 0 or ends is not None and left < RESTED)


def _empty(town: Town, store: StoreId, ends: int | None, hour: Callable[[StoreId], int]) -> int:
    there = amount_in(town.economy, store)
    if any(b.store == store for b in open_backings(town)):
        return 0
    if ends is None:
        return 0 if there else max(1, hour(store))
    return ends if there < min(ends, cap(town, store)) else 0
