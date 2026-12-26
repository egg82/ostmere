"""What the sheets count of raids, carts and the old oil, read off the economy alone."""
from collections.abc import Callable, Iterable, Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.conditions import Value
from ...design.ids import EffectId, StateId
from ...engine.core.ids import CardId, StoreId
from ..state import Economy
from .jars import all_burned

CARTS_ROBBED, FUEL_ROBBED, SMALL_CARTS = "carts:robbed", "carts:fuel", "carts:small"
"""Tallies: carts robbed on the line since `carried_up`; the carts of fuel for the post that were robbed; and one that is there while small carts run, as the line's page sets it."""
STRETCHES = tuple(StateId(f"lamps_{n}") for n in (1, 2, 3))
"""The lamps that stand on the road, by stretch. `spacing` is only how the next is lit."""
STONE, SILVER = EffectId("iv-7/r_lodge_stones"), EffectId("iv-7/r_lodge_silver")
"""What binding takes of the store, and the silver that stands for one stone of it."""
BOUND, PLAIN, LIT = "lodge:bound", "lodge:plain", "lodge:lit:"
"""Tallies (nights/bound.py): the lamps bound and plain, and, before a stretch's name, how many of its lamps were counted."""
DEEP_STRIP, DEEP_IN = CardId("deep_strip"), "deep:stored"
"""The card that brings up whatever is left in the deep stacks, and a tally: the loads of `deep_loads` that are in their stores."""
DEEP = ((StoreId("ward_stones"), 0, 6), (StoreId("lens"), 6, 12), (StoreId("silver"), 12, 24))
"""The stacks' loads by store: those after the first number, up to the second (EN162)."""
LESS_DEEP = "less_deep_loads"
"""The sheets' scope of the pays that are the stacks' whole stock."""


def rest_of_deep(economy: Economy, scope: str | None, moves: Iterable[tuple[StoreId, Fraction]]) -> tuple[tuple[StoreId, Fraction], ...]:
    """What the stripping pays, less the loads that came up before it."""
    if scope != LESS_DEEP:
        return tuple(moves)
    stored = economy.tallies.get(DEEP_IN, 0)
    up = {store: max(0, min(stored, last) - first) for store, first, last in DEEP}
    return tuple((store, max(Fraction(0), n - up[store])) for store, n in moves)


def _lodge(name: str) -> Callable[[Economy], Value]:
    """No number where no lamp was counted."""
    return lambda economy: economy.tallies.get(name)


def sized(economy: Economy, small: bool) -> Economy:
    tallies = {name: n for name, n in economy.tallies.items() if name != SMALL_CARTS}
    return replace(economy, tallies={**tallies, SMALL_CARTS: 1} if small else tallies)


COUNTED: Mapping[str, Callable[[Economy], Value]] = {
    "lamps_bound": _lodge(BOUND), "lamps_plain": _lodge(PLAIN),
    "cart_lost": lambda economy: CARTS_ROBBED in economy.tallies,
    "cart_gone": lambda economy: economy.tallies.get(FUEL_ROBBED, 0) >= 1,
    "carts_gone": lambda economy: economy.tallies.get(FUEL_ROBBED, 0) >= 2,
    "cart_size": lambda economy: "small" if SMALL_CARTS in economy.tallies else "big",
    "raid_took": lambda economy: economy.raids.took,
    "old_oil_gone": all_burned,
    "gate_raided": lambda economy: any(place == "town" for place, _, _ in economy.raids.untold),
}
"""By state."""
