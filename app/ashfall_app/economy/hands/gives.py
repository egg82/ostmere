"""What a hand-hour on a card gives (format.md, "Standing cards"): the figures of its record, with the rates on them. They go in one
order, whoever does the work: first a rate that sets a figure stands in its place, then those that multiply it and those that take a
share act on what is left, one after the other (i-2/r_fog_wall), so that their order makes no difference.

`takes` is for each item made, so a rate on what an hour makes moves what it takes as well. One that is `per: used` is of each thing as
it is used or made: the card takes what it did, and gives more or less for it."""
from collections.abc import Iterable, Mapping
from fractions import Fraction

from ...design.cards import Card, Standing
from ...design.effects import CardTarget, Do, Effect, On, Per, PlaceTarget, StoreTarget
from ...design.ids import EffectId, PlaceId
from ...engine.core.ids import CardId, StoreId

type Figures = Mapping[StoreId, Fraction]

FIRST_MADE = {PlaceId("game:pot"): StoreId("meals")}
"""A place that is any of several cards, by the first thing they make."""
SCOPE_IS_NO_MAKER = frozenset({EffectId("i-2/r_fog_wall"), EffectId("iii-3/r_air_open")})
"""Their `scope` is a build that their `when` waits for, and they act on every card that makes the thing. No field in the sheets says so."""


def on_a_card(effect: Effect) -> bool:
    """It changes a figure, and adds nothing of its own. A share can only be taken, and only of what an hour makes."""
    if effect.on is not On.YIELD or not isinstance(effect.amount, Fraction):
        return False
    if effect.unit == "fraction":
        return effect.op is Do.TAKE and effect.per in (Per.STANDING, Per.NIGHT)
    return effect.unit is None and (effect.op is Do.TIMES and effect.per in (Per.STANDING, Per.USED)
                                    or effect.op is Do.SET and effect.per is Per.STANDING)


def reaches(effect: Effect, card: Card) -> bool:
    """The card makes what the rate is on, and it is one of those that the rate's scope names, or any where it names
    none or only the thing itself."""
    if card.standing is None or not on_a_card(effect):
        return False
    made, taken = ({store for store, _ in of} for of in (card.standing.makes, card.standing.takes))
    if not made & {t.store for t in effect.reaches if isinstance(t, StoreTarget)}:
        return False
    if effect.per is Per.USED and not all(isinstance(t, StoreTarget) and t.store in made | taken for t in effect.each):
        return False
    return not effect.within or effect.id in SCOPE_IS_NO_MAKER or any(
        t in effect.reaches or isinstance(t, CardTarget) and t.card == card.id
        or isinstance(t, PlaceTarget) and FIRST_MADE.get(t.place) == card.standing.makes[0][0] for t in effect.within)


def by_card(effects: Iterable[Effect], cards: Iterable[Card]) -> Mapping[CardId, tuple[Effect, ...]]:
    changing = [e for e in effects if on_a_card(e)]
    found = {card.id: tuple(e for e in changing if reaches(e, card)) for card in cards}
    return {card: rates for card, rates in found.items() if rates}


def by_pay(effects: Iterable[Effect], cards: Iterable[Card]) -> Mapping[EffectId, tuple[Effect, ...]]:
    """What multiplies a pay each time its card finishes, by the pay."""
    each = [e for e in effects if e.on is On.YIELD and e.op is Do.TIMES and e.per is Per.EACH and e.unit is None]
    out: dict[EffectId, tuple[Effect, ...]] = {}
    for card in cards:
        for pay, _ in card.pays:
            if on := tuple(e for e in each if CardTarget(card.id) in e.each and set(e.reaches) & set(pay.reaches)):
                out[pay.id] = on
    return out


def an_hour(work: Standing, rates: tuple[Effect, ...]) -> tuple[Figures, Figures]:
    """What a hand-hour makes, which `takes` goes by, and what comes of it."""
    made = {store: _set(store, rates, n) * _times(store, [e for e in rates if e.per is not Per.USED]) for store, n in work.makes}
    return made, {store: n * _times(store, [e for e in rates if e.per is Per.USED]) for store, n in made.items()}


def _set(store: StoreId, rates: tuple[Effect, ...], record: Fraction) -> Fraction:
    """The latest in the story, where several do."""
    return next((e.amount for e in reversed(rates) if e.op is Do.SET and StoreTarget(store) in e.reaches
                 and isinstance(e.amount, Fraction)), record)


def _times(store: StoreId, rates: Iterable[Effect]) -> Fraction:
    by = Fraction(1)
    for e in rates:
        if e.op is not Do.SET and StoreTarget(store) in e.reaches and isinstance(e.amount, Fraction):
            by *= 1 - e.amount if e.op is Do.TAKE else e.amount
    return by
