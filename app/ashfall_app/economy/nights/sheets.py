"""The map's sheets that come clear while the house is lit (ii-6/r_lit_sheets, ruling 1072), and all else the economy itself has to set in
the story: the dawns of lessons done too (iii-7/r_letters_day). What has come of the next one is a tally under the rate's id, so a part
of one is kept while nothing comes."""
from dataclasses import replace
from fractions import Fraction

from ...design.cards import AddTo, Sets, SetTo
from ...design.conditions import Fact
from ...design.evaluate import first
from ...design.ids import EffectId, StateId
from ...design.parts.worked_out import left_at
from ...engine.core.units import QUANTITY_SCALE
from ..cardlife.hurts import mended
from ..settling.spans import moved, reaches
from ..stages import finished
from ..state import UNTOUCHED, Economy
from ..stores import Town, acts
from .lamps import NIGHT_FACE, SHUT, face_shuts

R_LIT_SHEETS = EffectId("ii-6/r_lit_sheets")
R_ONE_SHEET = EffectId("ii-6/r_one_sheet")
"""The first night's sheet, which the story sets itself."""
SHEETS = StateId("wall_sheets")
MOST = 5
"""Ruling 1072, the first night's among them."""
R_LETTERS_DAY = EffectId("iii-7/r_letters_day")
R_DAWN_PRUDENCE = EffectId("iii-7/r_dawn_prudence")
LETTERS = StateId("letters_done")


def lesson(town: Town) -> Economy:
    """The tally with one dawn of lessons more, while they go on."""
    effects, economy = town.plan.catalogue.effects, town.economy
    rate, slower = effects.get(R_LETTERS_DAY), effects.get(R_DAWN_PRUDENCE)
    if rate is None or not acts(town, rate):
        return economy
    assert isinstance(rate.amount, Fraction)
    n = rate.amount
    if slower and acts(town, slower):
        assert isinstance(slower.amount, Fraction)
        n *= slower.amount
    return replace(economy, tallies={**economy.tallies, R_LETTERS_DAY: economy.tallies.get(R_LETTERS_DAY, 0) + int(n * QUANTITY_SCALE)})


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
    """What a healed hurt ends, and each sheet that has come clear and dawn of lessons done, taken off its tally as it is handed on."""
    economy, healed = mended(town)
    if R_LETTERS_DAY not in economy.tallies:  # The first dawn of lessons is counted as they begin, and each one after at its dawn.
        economy = lesson(replace(town, economy=economy))
    if dawns := economy.tallies.get(R_LETTERS_DAY, 0) // QUANTITY_SCALE:
        economy = replace(economy, tallies={**economy.tallies, R_LETTERS_DAY: economy.tallies[R_LETTERS_DAY] - dawns * QUANTITY_SCALE})
        healed = (*healed, {LETTERS: AddTo(dawns)})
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


def withdrawn(town: Town) -> tuple[Economy, tuple[Sets, ...]]:
    """What the economy has to tell the story before anything else moves: what `to_set` has, and a setting whose value isn't
    offered now, which falls to the first that is. The card says so until the player changes it (EN39)."""
    economy, healed = to_set(town)
    sets = list(healed)
    for card in town.plan.settable:
        state = economy.cards.get(card.id, UNTOUCHED)
        if finished(state, card) or not town.facts.holds(card.when):
            continue
        for setting in card.settings:
            now, offered = town.facts.value(left_at(setting.state)), first(setting.values, town.facts.holds)
            if setting.state == NIGHT_FACE and face_shuts(replace(town, economy=economy)):
                offered = (SHUT,)
            if now is not None and offered and now not in offered:
                sets.append({setting.state: SetTo(offered[0])})
                state = replace(state, fell=state.fell | {setting.state})
                economy = replace(economy, cards={**economy.cards, card.id: state})
    return economy, tuple(sets)
