"""The stones under the lodge's lamps, as a stretch is lit (EN13; iv-7's gaps 11, 13 and 67): each lamp bound takes one stone more
than the one before, silver stands for a stone, and the lamps past what is there are plain or dim, as the card was set."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.conditions import Fact
from ...design.ids import StateId
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..changes import shift
from ..state import CardState, Economy
from ..stores import Town, amount_in
from .counted import BOUND, LIT, PLAIN, SILVER, SPENT, STONE, STRETCHES, UNCOUNTED

DEEP_STONES = 6
"""The first loads of `deep_loads` are ward-stones, which the state `ward_stones` doesn't count."""


def lit(town: Town, state: CardState) -> Economy:
    """`town` is as the card finished, after its marks. A card that finished before its `before` kept the stretches counts nothing."""
    economy = town.economy
    new = {s: _whole(town.facts.value((Fact.STATE, s))) - _whole(state.before[s]) for s in STRETCHES if s in state.before}
    if town.facts.value((Fact.STATE, "o_cold")) != "lodge" or not any(n > 0 for n in new.values()):
        return economy
    tallies = dict(economy.tallies)
    lamps = sum(max(0, n) for n in new.values())
    bound, spent, silver = _bind(town, tallies, lamps)
    mix = state.settings.get(StateId("lodge_mix"), town.facts.value((Fact.STATE, "lodge_mix")))
    tallies[BOUND] = tallies.get(BOUND, 0) + bound
    tallies[PLAIN] = tallies.get(PLAIN, 0) + (lamps - bound if mix == "plain" else 0)
    tallies[SPENT] = tallies.get(SPENT, 0) + spent
    for stretch, n in new.items():
        tallies[LIT + stretch] = tallies.get(LIT + stretch, 0) + max(0, n)
    if any(_whole(town.facts.value((Fact.STATE, s))) > tallies.get(LIT + s, 0) for s in STRETCHES):
        tallies[UNCOUNTED] = 1
    else:
        tallies.pop(UNCOUNTED, None)
    if silver:
        economy = shift(town, StoreId("silver"), -silver * QUANTITY_SCALE)
    return replace(economy, tallies=tallies)


def _bind(town: Town, tallies: Mapping[str, int], lamps: int) -> tuple[int, int, int]:
    """How many of `lamps` the stones go to, the stones that takes from those lifted, and the silver."""
    effects, facts = town.plan.catalogue.effects, town.facts
    step, per = (_whole_amount(effects[i].amount) for i in (STONE, SILVER))
    deep = min(_whole(facts.value((Fact.STATE, "deep_loads"))), DEEP_STONES)
    stones = max(0, _whole(facts.value((Fact.STATE, "ward_stones"))) + deep - tallies.get(SPENT, 0))
    silver = amount_in(town.economy, StoreId("silver")) // QUANTITY_SCALE
    bound = spent = paid = 0
    while bound < lamps:
        price = step * (tallies.get(BOUND, 0) + bound + 1)
        lifted = min(stones - spent, price)
        owed = (price - lifted) * per
        if owed > silver - paid:
            break
        bound, spent, paid = bound + 1, spent + lifted, paid + owed
    return bound, spent, paid


def _whole_amount(amount: object) -> int:
    assert isinstance(amount, Fraction) and amount.denominator == 1, amount
    return int(amount)


def _whole(value: object) -> int:
    return value if isinstance(value, int) else 0
