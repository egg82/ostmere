"""The lamps that are out while nobody has said how the road's oil is kept: each may crack its lens on the first nights of it, and after
the last of those the lenses are indoors (EN87)."""
from collections.abc import Callable, Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.conditions import Value
from ...design.ids import EffectId, OutcomeId, StateId
from ...engine.core.ids import CardId
from ..cardlife.odds import roll
from ..nights.lamps import CRACKED, lens_cracked, pair_dark
from ..settling.counts import FAR_PAIR
from ..state import Economy
from ..stores import Town, acts

CRACK, TAKEN_IN = EffectId("v-1/r_dark_crack"), EffectId("v-1/r_dark_lens")
NIGHTS = "dark_nights"
"""A tally that only grows: the dark nights so far. At `r_dark_lens` the lenses are indoors."""
BACK = "lenses_back"
"""A tally: when the walk that put the lenses back in the lamps was done."""


def lens_in(town: Town) -> bool:
    taken_in = town.plan.catalogue.effects.get(TAKEN_IN)
    if taken_in is None or BACK in town.economy.tallies:
        return False
    assert isinstance(taken_in.amount, Fraction)
    return town.economy.tallies.get(NIGHTS, 0) >= taken_in.amount


LENSES: Mapping[StateId, Callable[[Town], Value]] = {StateId("lens_in"): lens_in,
                                                      StateId("lens_cracked"): lambda town: lens_cracked(town.economy)}
"""The two counts of the sheets that are kept of the lenses."""


def cracked(town: Town, visited: bool, seed: int) -> Economy:
    """The night that ends at this dawn. `visited`: the player looked in on the day before it."""
    effects = town.plan.catalogue.effects
    crack, taken_in = effects.get(CRACK), effects.get(TAKEN_IN)
    if crack is None or taken_in is None or not acts(pair_dark(town), crack):
        return town.economy
    assert isinstance(crack.amount, Fraction) and isinstance(taken_in.amount, Fraction)
    nights = town.economy.tallies.get(NIGHTS, 0)
    if nights >= taken_in.amount:
        return town.economy
    tallies = {**town.economy.tallies, NIGHTS: nights + 1}
    part, whole = crack.amount.as_integer_ratio()
    chances = ((OutcomeId("cracked"), part), (OutcomeId("whole"), whole - part))
    for lamp in range(1, FAR_PAIR + 1) if visited else ():
        name = f"{CRACKED}{lamp}"
        if name not in tallies and roll(seed, CardId(f"{CRACK}:{lamp}"), nights, chances) == "cracked":
            tallies[name] = town.economy.time
    return replace(town.economy, tallies=tallies)
