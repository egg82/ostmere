"""The map's sheets that come clear while the house is lit (ii-6/r_lit_sheets, ruling 1072), and all else the economy itself has to set in
the story. What has come of the next sheet is a tally under the rate's id, so a part of a day is kept through the dark."""
from dataclasses import replace
from fractions import Fraction

from ...design.cards import AddTo, Sets
from ...design.conditions import Fact
from ...design.ids import EffectId, StateId
from ...engine.core.units import QUANTITY_SCALE
from ..cardlife.hurts import mended
from ..settling.spans import moved, reaches
from ..state import Economy
from ..stores import Town, acts

R_LIT_SHEETS = EffectId("ii-6/r_lit_sheets")
R_ONE_SHEET = EffectId("ii-6/r_one_sheet")
"""The first night's sheet, which the story sets itself."""
SHEETS = StateId("wall_sheets")
MOST = 5
"""Ruling 1072, the first night's among them."""


def clearing(town: Town, to: int) -> dict[str, int]:
    """The tally as of `to`."""
    if not (due := _due(town)):
        return {}
    return {R_LIT_SHEETS: town.economy.tallies.get(R_LIT_SHEETS, 0) + moved(due[0], town.economy.time, to)}


def clears_at(town: Town) -> list[int]:
    """When the next sheet is clear, so that time stops there."""
    if not (due := _due(town)):
        return []
    when = reaches(due[0], town.economy.time, QUANTITY_SCALE - town.economy.tallies.get(R_LIT_SHEETS, 0))
    return [] if when is None else [when]


def to_set(town: Town) -> tuple[Economy, tuple[Sets, ...]]:
    """What a healed hurt ends, and each sheet that has come clear, taken off the tally as it is handed on."""
    economy, healed = mended(town)
    due, tally = _due(town), economy.tallies.get(R_LIT_SHEETS, 0)
    if not due or not (more := min(tally // QUANTITY_SCALE, due[1])):
        return economy, healed
    tallies = {**economy.tallies, R_LIT_SHEETS: tally - more * QUANTITY_SCALE}
    return replace(economy, tallies=tallies), (*healed, {SHEETS: AddTo(more)})


def _due(town: Town) -> tuple[Fraction, int] | None:
    """Sheets an hour and how many the wall still takes, while they come."""
    rate = town.plan.catalogue.effects.get(R_LIT_SHEETS)
    if rate is None or not acts(town, rate):
        return None
    there = town.facts.value((Fact.STATE, SHEETS))
    assert isinstance(there, int) and isinstance(rate.amount, Fraction)
    return (rate.amount / 24, MOST - there) if there < MOST else None
