"""The Arcana level that a later discount counts from (EN84)."""
from dataclasses import replace

from ..design.ids import StretchId
from .state import Economy

COUNTS_FROM = StretchId("iv-1")
"""The stretch whose opening it is kept at."""


def keep_level(economy: Economy, opened: bool, level: int) -> Economy:
    """To be called whenever `opened` may have changed, and once as a save is loaded: `opened` is that COUNTS_FROM's `opens` holds,
    and `level` is the player's now. A save that passed the opening without keeping one takes today's."""
    if not opened or economy.arcana_from is not None:
        return economy
    return replace(economy, arcana_from=level)


def gained(economy: Economy, level: int) -> int:
    """The sheets' `arcana_level`: levels since the opening, none before it."""
    return 0 if economy.arcana_from is None else max(0, level - economy.arcana_from)
