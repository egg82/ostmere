"""What is lit tonight when the oil is short. At dusk the lamps go in one order, which the burning, the texts and the counts all read:
the mine's second face shuts (EN126); only then do the night walk and the watch's reading lamp go dark, by their own `when` on
`oil_out`; the road north goes without before any lamp of the town (EN129); and the rest share what there is."""
import math
from dataclasses import replace
from fractions import Fraction

from ...design.conditions import Fact
from ...design.ids import StateId
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..limits.held import FED_LAST
from ..shares import NONE
from ..state import Economy
from ..stores import LAMP_OIL, Town, amount_in, tonight

UNLIT = "unlit:"
"""A tally by state: the dusk that last found too little oil for the lamps it stands for. Absent when that dusk found enough."""
OIL_OUT, OIL_LOW = StateId("oil_out"), StateId("oil_low")
LIT = frozenset({OIL_OUT, OIL_LOW})
"""The states whose lamps are out, which a dusk reads as if none were."""
ROAD_NIGHTS = 3
"""Of the whole road, for its furthest lamps to be lit again (EN129)."""
NIGHT_FACE, OPEN, SHUT = StateId("night_face"), "open", "shut"
"""The setting that shuts by itself before any lamp goes dark. No field of the sheets names it."""


def went_dark(economy: Economy) -> bool:
    """This dusk's lamps have been read and found short. A setting that falls for it doesn't light them again."""
    return any(economy.tallies.get(UNLIT + state) == economy.dusk for state in LIT)


def _wanted(town: Town) -> tuple[Fraction, Fraction]:
    """Lamp-nights that tonight takes of the town's store: all told, and of that by the road."""
    wants = tonight(town, LAMP_OIL)
    return sum(wants.values(), NONE), sum((n for source, n in wants.items() if source in FED_LAST[LAMP_OIL]), NONE)


def _there(town: Town) -> Fraction:
    return Fraction(amount_in(town.economy, LAMP_OIL), QUANTITY_SCALE)


def face_shuts(town: Town) -> bool:
    """At dusk the store can't feed the town's lamps with every face open, and shutting one saves oil. Nothing is dark yet: that is
    read again once the face is shut."""
    economy = town.economy
    if economy.time != economy.dusk or went_dark(economy) or town.facts.value((Fact.STATE, NIGHT_FACE)) != OPEN:
        return False
    whole, road = _wanted(town)
    if _there(town) >= whole - road:
        return False
    shut, _ = _wanted(replace(town, facts=town.facts.supposing({(Fact.STATE, NIGHT_FACE): SHUT})))
    return shut < whole


def face_fell(economy: Economy) -> bool:
    """A face shut by itself for the oil, and the player hasn't set it since (EN126)."""
    return any(NIGHT_FACE in state.fell for state in economy.cards.values())


def darkened(town: Town) -> Economy:
    """What the store holds at dusk against the whole of tonight's need, the town's lamps first and then the road's. Item S3 brings how
    many lamps the road has, the far pair's own tank (EN130), and what `oil_low` means after `where_house`."""
    if face_shuts(town):
        return town.economy
    (whole, road), there = _wanted(town), _there(town)
    tallies = dict(town.economy.tallies)
    was_low = UNLIT + OIL_LOW in tallies
    unlit = {OIL_OUT: there < whole - road, OIL_LOW: road > 0 and (there < whole or was_low and there < ROAD_NIGHTS * road)}
    for state, is_so in unlit.items():
        if is_so:
            tallies[UNLIT + state] = town.economy.time
        elif tallies.get(UNLIT + state) != town.economy.time:
            tallies.pop(UNLIT + state, None)
    return replace(town.economy, tallies=tallies)


def _a_night(town: Town) -> Fraction:
    """Engine units of lamp oil that tonight takes, by the reading the lamps burn by."""
    return _wanted(town)[0] * QUANTITY_SCALE


def nights_of_oil(town: Town) -> int | None:
    """How many the store lasts at tonight's rate, rounded down (EN128). Unset where nothing burns."""
    night = _a_night(town)
    return int(amount_in(town.economy, LAMP_OIL) // night) if night > 0 else None


def nights_of_oil_turns(town: Town) -> tuple[tuple[StoreId, int], ...]:
    """The amounts from which up it is as many as now, and one more."""
    night, nights = _a_night(town), nights_of_oil(town)
    return () if nights is None else tuple((LAMP_OIL, math.ceil(n * night)) for n in (nights, nights + 1))
