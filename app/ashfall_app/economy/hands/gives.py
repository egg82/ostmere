"""What a hand-hour on a card gives (format.md, "Standing cards"): the figures of its record, with the rates on them. They go in one
order, whoever does the work (format.md, "Rules for writers"): a rate that sets a figure stands in its place, then what adds to it or takes
from it in whole units, then what multiplies or divides it, and last the shares, each off what the one before left.

`takes` is for each item made, so a rate on what an hour makes moves what it takes as well. One that is `per: used` is of each thing as
it is used or made: the card takes what it did, and gives more or less for it."""
from collections.abc import Iterable, Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.cards import Card, Standing
from ...design.catalogue import Catalogue
from ...design.effects import CardTarget, Do, Effect, On, Per, PlaceTarget, StoreTarget
from ...design.ids import WALK_ALONE, EffectId, PlaceId
from ...engine.core.ids import CardId, StoreId

type Figures = Mapping[StoreId, Fraction]

FIRST_MADE = {PlaceId("game:pot"): StoreId("meals")}
"""A place that is any of several cards, by the first thing they make."""


def on_a_card(effect: Effect) -> bool:
    """It changes a figure, and adds nothing of its own. A share can only be taken, and only of what an hour makes."""
    if effect.on is not On.YIELD or not isinstance(effect.amount, Fraction):
        return False
    if effect.unit == "fraction":
        return effect.op is Do.TAKE and effect.per in (Per.STANDING, Per.NIGHT, Per.USED)
    return effect.unit is None and (effect.per is Per.STANDING or effect.op in (Do.TIMES, Do.DIVIDE) and effect.per is Per.USED)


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
    return not effect.within or any(
        t in effect.reaches or isinstance(t, CardTarget) and t.card == card.id
        or isinstance(t, PlaceTarget) and FIRST_MADE.get(t.place) == card.standing.makes[0][0] for t in effect.within)


def by_card(effects: Iterable[Effect], cards: Iterable[Card]) -> Mapping[CardId, tuple[Effect, ...]]:
    changing = [e for e in effects if on_a_card(e)]
    found = {card.id: tuple(e for e in changing if reaches(e, card)) for card in cards}
    return {card: rates for card, rates in found.items() if rates}


def handed(catalogue: Catalogue) -> set[EffectId]:
    """A card's pays and an answer's cost, which the story asks for."""
    pays = {effect.id for card in catalogue.cards.values() for effect, _ in card.pays}
    answers = [a for q in catalogue.questions.values() for a in (*q.answers, *q.changes, *((q.left,) if q.left else ()))]
    return pays | {effect.id for a in answers for case in a.cost for effect in case.value}


ANY_STORE = StoreTarget(StoreId("loads"))
"""A rate on this is on whatever a pay brings in (ii-7/r_way_party)."""


def by_pay(effects: Iterable[Effect], cards: Iterable[Card]) -> Mapping[EffectId, tuple[Effect, ...]]:
    """What changes a pay each time its card finishes, by the pay: what multiplies it, of what comes with the card, of the pay's own
    store, and of what is on the card itself, which is of all that it pays; and what is added to a walk made alone, which
    keeps that walk as its only `each`."""
    times = [e for e in effects if e.on is On.YIELD and e.op is Do.TIMES and e.unit is None]
    added = [e for e in effects if e.on is On.YIELD and e.op is Do.ADD and e.scope == WALK_ALONE and e.per is Per.EACH]
    out: dict[EffectId, tuple[Effect, ...]] = {}
    for card in cards:
        at = CardTarget(card.id)
        for pay, _ in card.pays:
            on = tuple(e for e in times if e.per is Per.EACH and at in e.each and {*pay.reaches, ANY_STORE} & set(e.reaches)
                       or e.per is Per.STANDING and at in e.reaches)
            if on := (*(replace(e, each=(at,)) for e in added if at in e.each), *on):
                out[pay.id] = on
    return out


def an_hour(work: Standing, rates: tuple[Effect, ...]) -> tuple[Figures, Figures]:
    """What a hand-hour makes, which `takes` goes by, and what comes of it."""
    made = {store: _figure(store, n, [e for e in rates if e.per is not Per.USED]) for store, n in work.makes}
    return made, {store: _figure(store, n, [e for e in rates if e.per is Per.USED]) for store, n in made.items()}


def _figure(store: StoreId, record: Fraction, rates: Iterable[Effect]) -> Fraction:
    """Where several set it, the latest in the story does. An hour never makes less than none."""
    rates = tuple(rates)
    on = [(e.op, e.unit, e.amount) for e in rates if StoreTarget(store) in e.reaches and isinstance(e.amount, Fraction)]
    n = next((amount for op, _, amount in reversed(on) if op is Do.SET), record)
    n += sum((amount if op is Do.ADD else -amount for op, unit, amount in on if unit is None and op in (Do.ADD, Do.TAKE)), Fraction(0))
    return shared(store, max(n, Fraction(0)), rates)


def shared(store: StoreId, n: Fraction, rates: Iterable[Effect]) -> Fraction:
    """What multiplies or divides a figure, then the shares. What comes with each thing used is in `n` by now."""
    on = [(e.op, e.unit, e.amount) for e in rates if StoreTarget(store) in e.reaches and isinstance(e.amount, Fraction)]
    for op, _, amount in on:
        n = n * amount if op is Do.TIMES else n / amount if op is Do.DIVIDE else n
    for _, unit, amount in on:
        n = n * (1 - amount) if unit == "fraction" else n
    return n
