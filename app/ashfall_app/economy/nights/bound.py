"""The lodge's lamps and the one store of ward-stones (EN162): what a card or the deep stacks bring goes into it, and each lamp that
stands is bound from it once, from the gate outward. Each takes one stone more than the one before, silver stands for a stone, and
the lamps past what is there are plain or dim, as `lodge_mix` is set."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.cards import AddTo, Card
from ...design.conditions import Fact
from ...design.ids import EffectId, StateId
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..changes import shift
from ..hands.claims import owe
from ..state import Economy
from ..stores import Town, amount_in
from .counted import BOUND, DEEP, DEEP_IN, DEEP_STRIP, LIT, PLAIN, SILVER, STONE, STRETCHES

STONES, SHARE = StoreId("ward_stones"), EffectId("iv-7/r_lodge_share")


def lifted(town: Town, card: Card) -> Economy:
    """The card has just finished, and what its marks say of ward-stones goes into the store."""
    n = sum(sets.by for mark in card.marks if town.facts.holds(mark.when)
            if isinstance(sets := mark.sets.get(StateId(STONES)), AddTo))
    return shift(town, STONES, int(n * QUANTITY_SCALE)) if n else town.economy


def hauled(town: Town) -> Economy:
    """Each load of the deep stacks that has come up goes into its store, once. The stripping pays the rest itself."""
    economy = town.economy
    stored, loads = economy.tallies.get(DEEP_IN, 0), _whole(town.facts.value((Fact.STATE, "deep_loads")))
    strip = economy.cards.get(DEEP_STRIP)
    if loads <= stored or strip is not None and strip.stage:
        return economy
    for store, first, last in DEEP:
        if n := max(0, min(loads, last) - max(stored, first)):
            economy = shift(replace(town, economy=economy), store, n * QUANTITY_SCALE)
    return replace(economy, tallies={**economy.tallies, DEEP_IN: loads})


def lit(town: Town, settings: Mapping[StateId, object] = {}) -> Economy:
    """Binds the lamps that stand and were not counted: those a card has just lit, with its `settings`, and every one of them when
    the lodge is picked."""
    economy = town.economy
    if town.facts.value((Fact.STATE, "o_cold")) != "lodge":
        return economy
    new = {s: n for s in STRETCHES if (n := _whole(town.facts.value((Fact.STATE, s))) - economy.tallies.get(LIT + s, 0)) > 0}
    if not new:
        return economy
    tallies, lamps = dict(economy.tallies), sum(new.values())
    bound, spent, silver = _bind(town, lamps)
    mix = settings.get(StateId("lodge_mix"), town.facts.value((Fact.STATE, "lodge_mix")))
    tallies[BOUND] = tallies.get(BOUND, 0) + bound
    tallies[PLAIN] = tallies.get(PLAIN, 0) + (lamps - bound if mix == "plain" else 0)
    for stretch, n in new.items():
        tallies[LIT + stretch] = tallies.get(LIT + stretch, 0) + n
    for store, taken in ((STONES, spent), (StoreId("silver"), silver)):
        if taken:
            economy = shift(replace(town, economy=economy), store, -taken * QUANTITY_SCALE)
    economy = replace(economy, tallies=tallies)
    share = town.plan.catalogue.effects[SHARE]
    if not bound:
        return economy
    assert isinstance(share.amount, Fraction)
    return owe(replace(town, economy=economy), replace(share, amount=share.amount * bound, each=()))


def price(town: Town, before: int) -> int:
    """The stones of the lamp that has `before` lamps bound ahead of it."""
    return _whole_amount(town.plan.catalogue.effects[STONE].amount) * (before + 1)


def _bind(town: Town, lamps: int) -> tuple[int, int, int]:
    """How many of `lamps` are bound, and the stones and the silver that takes."""
    per = _whole_amount(town.plan.catalogue.effects[SILVER].amount)
    stones, silver = (amount_in(town.economy, s) // QUANTITY_SCALE for s in (STONES, StoreId("silver")))
    bound = spent = paid = 0
    while bound < lamps:
        wanted = price(town, town.economy.tallies.get(BOUND, 0) + bound)
        stone = min(stones - spent, wanted)
        owed = (wanted - stone) * per
        if owed > silver - paid:
            break
        bound, spent, paid = bound + 1, spent + stone, paid + owed
    return bound, spent, paid


def _whole_amount(amount: object) -> int:
    assert isinstance(amount, Fraction) and amount.denominator == 1, amount
    return int(amount)


def _whole(value: object) -> int:
    return value if isinstance(value, int) else 0
