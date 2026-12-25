"""What the sheets count of raids and carts, read off the economy alone."""
from collections.abc import Callable, Mapping
from dataclasses import replace

from ...design.conditions import Value
from ..state import Economy

CARTS_ROBBED, FUEL_ROBBED, SMALL_CARTS = "carts:robbed", "carts:fuel", "carts:small"
"""Tallies: carts robbed on the line since `carried_up`; the carts of fuel for the post that were robbed; and one that is there while small carts run, as the line's page sets it."""


def sized(economy: Economy, small: bool) -> Economy:
    tallies = {name: n for name, n in economy.tallies.items() if name != SMALL_CARTS}
    return replace(economy, tallies={**tallies, SMALL_CARTS: 1} if small else tallies)


COUNTED: Mapping[str, Callable[[Economy], Value]] = {
    "cart_lost": lambda economy: CARTS_ROBBED in economy.tallies,
    "cart_gone": lambda economy: economy.tallies.get(FUEL_ROBBED, 0) >= 1,
    "carts_gone": lambda economy: economy.tallies.get(FUEL_ROBBED, 0) >= 2,
    "cart_size": lambda economy: "small" if SMALL_CARTS in economy.tallies else "big",
    "raid_took": lambda economy: economy.raids.took,
    "gate_raided": lambda economy: any(place == "town" for place, _, _ in economy.raids.untold),
}
"""By state."""
