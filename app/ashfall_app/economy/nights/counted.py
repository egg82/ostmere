"""What the sheets count of raids and carts, read off the economy alone."""
from collections.abc import Callable, Mapping
from dataclasses import replace

from ...design.conditions import Value
from ...design.ids import EffectId, StateId
from ..state import Economy

CARTS_ROBBED, FUEL_ROBBED, SMALL_CARTS = "carts:robbed", "carts:fuel", "carts:small"
"""Tallies: carts robbed on the line since `carried_up`; the carts of fuel for the post that were robbed; and one that is there while small carts run, as the line's page sets it."""
STRETCHES = tuple(StateId(f"lamps_{n}") for n in (1, 2, 3))
"""The lamps that stand on the road, by stretch. `spacing` is only how the next is lit."""
STONE, SILVER = EffectId("iv-7/r_lodge_stones"), EffectId("iv-7/r_lodge_silver")
"""What binding takes of the store, and the silver that stands for one stone of it."""
BOUND, PLAIN, SPENT, UNCOUNTED, LIT = "lodge:bound", "lodge:plain", "lodge:stones_spent", "lodge:uncounted", "lodge:lit:"
"""Tallies (nights/bound.py): the lamps bound and plain, the lifted stones under them, one that is there while a standing lamp was never counted, and, before a stretch's name, how many of its lamps were."""


def _lodge(name: str) -> Callable[[Economy], Value]:
    """No number where no stretch was counted, or where one that stands wasn't."""
    return lambda economy: None if UNCOUNTED in economy.tallies else economy.tallies.get(name)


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
    "gate_raided": lambda economy: any(place == "town" for place, _, _ in economy.raids.untold),
}
"""By state."""
