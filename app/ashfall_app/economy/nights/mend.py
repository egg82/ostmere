"""The walk to the far pair that lost its lenses in the dark nights, owed once the road's oil is answered (EN87)."""
from dataclasses import replace
from fractions import Fraction

from ...design.conditions import Fact
from ...engine.core.units import QUANTITY_SCALE
from ..hands.claims import owe
from ..state import Economy
from ..stores import Town, acts, amount_in, put
from .lamps import CRACKED, LENS, MEND, lens_cracked, pair_dark
from .lenses import BACK


def mended(town: Town) -> Economy:
    """Owes the walk, one for each cracked lens or one for those brought in whole, and when it is done takes the new lenses out of
    the store and has every lamp whole. The lamps are out, so the rate reads the pair as dark."""
    economy, mend = town.economy, town.plan.catalogue.effects.get(MEND)
    if mend is None:
        return economy
    cracked = lens_cracked(economy)
    if MEND in economy.spent:
        if any(claim.source == MEND and claim.done_at is None for claim in economy.claims):
            return economy
        left = amount_in(economy, LENS) - cracked * QUANTITY_SCALE
        stores = {**economy.stores, LENS: put(left, economy.time)} if cracked else economy.stores
        tallies = {name: at for name, at in economy.tallies.items() if not name.startswith(CRACKED)}
        spent = {e: n for e, n in economy.spent.items() if e != MEND}
        return replace(economy, stores=stores, spent=spent, tallies={**tallies, BACK: economy.time})
    if town.facts.value((Fact.STATE, "road_oil")) == "dark" or not acts(pair_dark(town), mend):
        return economy
    assert isinstance(mend.amount, Fraction)
    owed = owe(town, replace(mend, each=(), amount=mend.amount * max(1, cracked)))
    return replace(owed, spent={**owed.spent, MEND: 1})
