"""What is lit tonight when the oil is short. At dusk the lamps go in one order, which the burning, the texts and the counts all read:
the mine's second face shuts (EN126); only then do the night walk and the watch's reading lamp go dark, by their own `when` on
`oil_out`; the road north goes without before any lamp of the town (EN129); and the rest share what there is. After `where_house` the road
goes without only on an empty store that no way in use closes the gap of."""
import math
from dataclasses import replace
from fractions import Fraction

from ...design.conditions import Fact
from ...design.ids import EffectId, StateId
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..cardlife.on_it import on_it
from ..limits.held import FED_LAST
from ..limits.kinds import SOMEBODY_OUT, STEP_LAMP
from ..plan import FAR_OIL
from ..shares import NONE
from ..state import Claim, Economy
from ..settling.counts import FAR_LAMPS, TANKED
from ..stores import LAMP_OIL, Town, amount_in, put, tonight

UNLIT = "unlit:"
"""A tally by state: the dusk that last found too little oil for the lamps it stands for. Absent when that dusk found enough."""
OIL_OUT, OIL_LOW = StateId("oil_out"), StateId("oil_low")
LIT = frozenset({OIL_OUT, OIL_LOW})
"""The states whose lamps are out, which a dusk reads as if none were."""
ROAD_NIGHTS = 3
"""Of the whole road, for its furthest lamps to be lit again (EN129)."""
NIGHT_FACE, OPEN, SHUT = StateId("night_face"), "open", "shut"
"""The setting that shuts by itself before any lamp goes dark. No field of the sheets names it."""
OIL_FALLS = StateId("oil_falls")
HOUSE = "where_house"
"""The beat from which `oil_low` means an empty store with no way to close the gap in use (EN129)."""
RELIGHT = EffectId("iv-7/r_dark_relight")
"""The walk out to light the far pair again. The pair is dark until it is done (`relight_due`)."""


MEND = EffectId("v-1/r_dark_mend")
"""The walk that carries new lenses out, and puts those brought in back (EN87). The pair is out until it is done."""
LENS = StoreId("lens")
CRACKED = "cracked:"
"""A tally by dark lamp: when its lens cracked, until a new one is carried out."""


def lens_cracked(economy: Economy) -> int:
    return sum(name.startswith(CRACKED) for name in economy.tallies)


def walk_owed(economy: Economy) -> bool:
    return any(claim.source == RELIGHT and claim.done_at is None for claim in economy.claims)


def waits_for_oil(economy: Economy, claim: Claim) -> bool:
    """Nobody walks out while there is no oil for the pair, or with new lenses until the store holds them."""
    if claim.source == MEND and amount_in(economy, LENS) < lens_cracked(economy) * QUANTITY_SCALE:
        return True
    return claim.source in (RELIGHT, MEND) and UNLIT + OIL_LOW in economy.tallies


def went_dark(economy: Economy) -> bool:
    """This dusk's lamps have been read and found short, or the tank drawn on. A setting that falls for it doesn't light them again,
    and the tank pays once."""
    return any(economy.tallies.get(name) == economy.dusk for name in (TANKED, *(UNLIT + state for state in LIT)))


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


def road_night(town: Town, *, pair_lit: bool = False) -> Fraction:
    """Lamp-nights the road's lamps burn in a night, from whichever store. With `pair_lit`, were the far pair not dark."""
    return _wanted(_untanked(town, pair_lit))[1]


def face_fell(economy: Economy) -> bool:
    """A face shut by itself for the oil, and the player hasn't set it since (EN126)."""
    return any(NIGHT_FACE in state.fell for state in economy.cards.values())


def _after_house(town: Town) -> bool:
    return bool(town.facts.value((Fact.SEEN, HOUSE)))


def _all_lit(town: Town) -> Town:
    """As if the far lamps burned: the need of the whole road."""
    return replace(town, facts=town.facts.supposing({(Fact.STATE, FAR_LAMPS): "lit"}))


def pair_dark(town: Town) -> Town:
    """As if the far lamps were out."""
    return replace(town, facts=town.facts.supposing({(Fact.STATE, FAR_LAMPS): "dark"}))


def _untanked(town: Town, pair_lit: bool) -> Town:
    """As if the far pair burned none of its own tank tonight."""
    economy = replace(town.economy, tallies={n: v for n, v in town.economy.tallies.items() if n != TANKED})
    bare = replace(town, economy=economy)
    return _all_lit(bare) if pair_lit else bare


def _way_in_use(town: Town) -> bool:
    """One of what makes `oil_falls` 0. It is read with the far lamps lit: their being dark makes it 0 too, and `oil_low` itself
    brings that about."""
    return _all_lit(town).facts.value((Fact.STATE, OIL_FALLS)) == 0


def way_taken(town: Town) -> Economy:
    """After `where_house`, `oil_low` clears as soon as a way holds, at any hour."""
    if UNLIT + OIL_LOW not in town.economy.tallies or not (_after_house(town) and _way_in_use(town)):
        return town.economy
    return replace(town.economy, tallies={name: n for name, n in town.economy.tallies.items() if name != UNLIT + OIL_LOW})


def darkened(town: Town) -> Economy:
    """What the store holds at dusk against the whole of tonight's need, the town's lamps first and then the road's. Where the far
    pair would go dark and their tank holds a night of theirs, they burn it instead, and `oil_low` waits (EN130). A pair that waits
    for its walk burns none."""
    if face_shuts(town):
        return town.economy
    lit = _untanked(town, True)
    (whole, road), there = _wanted(lit), _there(town)
    tallies = dict(town.economy.tallies)
    if STEP_LAMP in town.plan.catalogue.effects and any(on_it(town.plan.catalogue, s) for s in town.economy.cards.values()):
        tallies[SOMEBODY_OUT] = town.economy.time
    was_low = UNLIT + OIL_LOW in tallies
    after = _after_house(town)
    short = there == 0 if after else road > 0 and there < whole
    low = not (after and _way_in_use(town)) and (short or was_low and there < ROAD_NIGHTS * road)
    pair = int((whole - _wanted(pair_dark(lit))[0]) * QUANTITY_SCALE)
    stores = town.economy.stores
    if low and 0 < pair <= amount_in(town.economy, FAR_OIL):
        low = False
        if not walk_owed(town.economy):
            stores = {**stores, FAR_OIL: put(amount_in(town.economy, FAR_OIL) - pair, town.economy.time)}
            tallies[TANKED] = town.economy.time
    elif tallies.get(TANKED) != town.economy.time:
        tallies.pop(TANKED, None)
    unlit = {OIL_OUT: there < whole - road, OIL_LOW: low}
    for state, is_so in unlit.items():
        if is_so:
            tallies[UNLIT + state] = town.economy.time
        elif tallies.get(UNLIT + state) != town.economy.time:
            tallies.pop(UNLIT + state, None)
    return replace(town.economy, stores=stores, tallies=tallies)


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


def days_of_oil(town: Town, comes: Fraction) -> int | None:
    """Days until the store is empty at tonight's rate less what comes in over a day (723). Unset where it doesn't fall."""
    falls = _a_night(town) - comes * QUANTITY_SCALE
    return int(amount_in(town.economy, LAMP_OIL) // falls) if falls > 0 else None
