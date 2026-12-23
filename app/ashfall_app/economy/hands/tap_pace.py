"""The pace of the player's hands. A tap keeps the one it began at to its end, and a mix goes by the needs that are felt now (main's
design/core/core.txt: "A tap on HANDS runs at the speed it had at its start")."""
from dataclasses import replace
from fractions import Fraction

from ...design.ids import PLAYER
from ..needs.felt import pace, slowing
from ..state import Day, Economy
from ..stores import Town
from .mixes import runs


def player_pace(town: Town) -> Fraction:
    needs, slowed = town.plan.catalogue.needs, town.economy.days.get(PLAYER, Day(None)).slowed
    kept = slowed is not None and runs(town, PLAYER).card == slowed[0]
    return pace(needs, town.facts, slowed[1] if slowed and kept else slowing(needs, town.facts))


def paced(town: Town) -> Economy:
    """What slows a tap is fixed as it begins, and forgotten as the hands leave it."""
    day = town.economy.days.get(PLAYER, Day(None))
    if day.tap == (day.slowed[0] if day.slowed else None):
        return town.economy
    slowed = None if day.tap is None else (day.tap, slowing(town.plan.catalogue.needs, town.facts))
    return replace(town.economy, days={**town.economy.days, PLAYER: replace(day, slowed=slowed)})
