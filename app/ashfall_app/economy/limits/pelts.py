"""Wolf hair after the first season (758): the pelts that the walks bring at a season's turn, and the combing of each one."""
from dataclasses import replace
from fractions import Fraction

from ...design.conditions import Fact
from ...design.ids import BeatId
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..changes import admitted, held, shift
from ..state import Economy
from ..stores import Town, acts, amount_in, cap
from .kinds import COMB, TURNS

PELTS, HAIR = StoreId("wolf_pelts"), StoreId("wolf_hair")
"""The unsinged pelts, and nothing else is one."""
IN_A_PACK = {"packs_of_two_pelts": 2}


def combed(town: Town) -> Economy:
    """Each pelt is used up for its hair as soon as there is room for all of it, and lies uncombed until then. One with more hair
    than the store can hold at all is combed while there is any room, whole."""
    rate, pelts = town.plan.catalogue.effects.get(COMB), amount_in(town.economy, PELTS)
    if rate is None or not pelts or not acts(town, rate):
        return town.economy
    assert isinstance(rate.amount, Fraction)
    room, each = held(town, HAIR).room, int(rate.amount * QUANTITY_SCALE)
    taken = pelts if room is None or int(pelts * rate.amount) <= room else room // each * QUANTITY_SCALE
    if not taken and room and each > cap(town, HAIR):
        taken = min(pelts, QUANTITY_SCALE)
    if not taken:
        return town.economy
    return shift(replace(town, economy=shift(town, PELTS, -taken)), HAIR, int(taken * rate.amount))


def turned(town: Town, by: BeatId | None) -> Economy:
    """What a season's turn brings. The turn that the scene a rate waits on makes is not yet after it. A rate with so many
    turns counts those at which it holds."""
    for name, turns in TURNS.items():
        rate, had = town.plan.catalogue.effects.get(name), town.economy.spent.get(name, 0)
        if rate is None or turns is not None and had >= turns or (Fact.SEEN, by) in rate.when.reads or not acts(town, rate):
            continue
        assert isinstance(rate.amount, Fraction)
        pack = int(rate.amount * IN_A_PACK.get(rate.unit or "", 1) * QUANTITY_SCALE)
        economy = shift(town, PELTS, admitted(town, PELTS, pack, True))
        town = replace(town, economy=economy if turns is None else replace(economy, spent={**economy.spent, name: had + 1}))
    return combed(town)
