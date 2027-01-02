"""What a trade run costs in points, a point being a root, and what a load of clay is worth toward it: the rates on worth that reach
a card or a store, and what that makes a run take beside its card's own inputs."""
from collections.abc import Callable, Mapping
from dataclasses import replace
from fractions import Fraction
from math import ceil, prod

from ...design.catalogue import Catalogue
from ...design.effects import CardTarget, Do, Effect, On, Per, StateTarget, StoreTarget
from ...design.cards import Card
from ...design.conditions import ALWAYS, Fact
from ...design.records import Move
from ...design.ids import BeatId, PersonId
from ...design.until_change.same import Same
from ...engine.core.ids import CardId, StoreId
from ...engine.core.segments import Segment, value_at
from ...engine.core.units import QUANTITY_SCALE
from ..food import MEALS, STRIPS, stewed
from ..settling.once import once
from ..stages import price
from ..state import Economy
from ..stores import Town, acts, put
from .later import FIRST_GOODS

SHARE, OF_FIRST, LOWEST = "fraction_of_base", "share_of_first_load", "lowest"
DAY = 86_400
CLAY, ROOTS = StoreId("clay"), StoreId("roots")
"""What a run is paid in, a point being a root."""
PRICE = frozenset({(Do.SET, "points"), (Do.ADD, "points"), (Do.ADD, SHARE), (Do.TIMES, None)})
"""The ways a rate on a card's worth bends its price, each by what it does and what it counts."""
WORTH = frozenset({(Do.SET, "points"), (Do.TIMES, None), (Do.ADD, OF_FIRST)})
"""And on a store's: the first load, each after it, and what comes back a day."""
WORTH_SCALE = DAY * 1000
"""A point of worth as a segment keeps it, so that a day's few hundredths of a load come back a whole number each second."""
_RUNS, _BEDS, _LOADS = Same[tuple[Effect, ...]](), Same[tuple[Effect, ...]](), Same[tuple[Effect, ...]]()
_BY_PARTY = Same[frozenset[CardId]]()


def of_runs(catalogue: Catalogue) -> tuple[Effect, ...]:
    """Every rate that is read here."""
    def read(e: Effect, kind: type, ways: frozenset[tuple[Do, str | None]]) -> bool:
        return (e.op, e.unit) in ways and any(isinstance(t, kind) for t in e.reaches)

    return _RUNS.of(catalogue, lambda: tuple(e for e in catalogue.effects.values() if e.on is On.WORTH and (read(e, CardTarget, PRICE) or read(e, StoreTarget, WORTH))))


def of_beds(catalogue: Catalogue) -> tuple[Effect, ...]:
    """The roots that a bed brings to each run."""
    return _BEDS.of(catalogue, lambda: tuple(e for e in catalogue.effects.values() if e.on is On.YIELD and e.unit == ROOTS and e.per is Per.EACH
                                             and any(isinstance(t, CardTarget) and t.card in catalogue.priced_in_points for t in e.each)))


def price_of(town: Town, card: CardId) -> tuple[Fraction, Fraction] | None:
    """The base and the price of one run. The base is the full price less what is counted off it, never under the lowest, and then
    what is put on flat. Each share is of the base, and the shares are added together. This is the price that is said: clay and a
    bed's roots come off it only in what the card takes (EN88). None while no full price holds."""
    rates = [e for e in of_runs(town.plan.catalogue) if CardTarget(card) in e.reaches and acts(town, e)]
    full = next((_amount(e) for e in rates if e.op is Do.SET and e.scope != LOWEST), None)
    if full is None:
        return None
    adds = [e for e in rates if e.op is Do.ADD and e.unit != SHARE]
    counted = sum((_amount(e) * _count(town, e) for e in adds if _is_counted(e)), full)
    floor = max((_amount(e) for e in rates if e.scope == LOWEST), default=counted)
    base = max(counted, floor) + sum(_amount(e) for e in adds if not _is_counted(e))
    shares = sum((_amount(e) * _count(town, e) for e in rates if e.unit == SHARE), Fraction(0))
    shares += sum((_amount(e) - 1 for e in rates if e.op is Do.TIMES), Fraction(0))
    return base, base * (1 + shares)


def _grown(town: Town, card: CardId) -> Fraction:
    """The roots that a bed brings to the run."""
    return sum((_amount(e) for e in of_beds(town.plan.catalogue) if CardTarget(card) in e.each and acts(town, e)), Fraction(0))


def worth(town: Town, store: StoreId, loads: int = 0, seconds: int = 0, before: int = 0) -> Fraction | None:
    """What a load of the store is worth, `before` so long has passed, so many more loads are paid then, and `seconds` go by after
    that. Never over a first load's. None for a store that no rate gives a worth."""
    rates = {(e.op, e.unit == OF_FIRST): e for e in of_runs(town.plan.catalogue) if StoreTarget(store) in e.reaches and acts(town, e)}
    first, each, back = rates.get((Do.SET, False)), rates.get((Do.TIMES, False)), rates.get((Do.ADD, True))
    if first is None or each is None:
        return None
    full = int(_amount(first) * WORTH_SCALE)
    rate = int(_amount(back) * _amount(first) * WORTH_SCALE / DAY) if back else 0
    now = town.economy.time
    kept = town.economy.worths.get(store)
    there = value_at(Segment(kept.start, kept.start_value, rate, full), now + before) if kept else full
    return min(Fraction(full), there * _amount(each) ** loads + rate * seconds) / WORTH_SCALE


def loads_in(town: Town, card: CardId, store: StoreId, taken: int) -> int:
    """The whole loads in so much of a store, in engine units, that a card takes."""
    size = _load(town, card, store)
    return taken // size if size else 0


def _by_party(catalogue: Catalogue) -> frozenset[CardId]:
    """Cards whose inputs go by who leaves on them, or by how many."""
    return frozenset(c.id for c in catalogue.cards.values() if any({(Fact.PARTY, c.id), (Fact.SENT, c.id)} & case.when.reads for case in c.inputs))


def takes(town: Town, card: Card, people: tuple[PersonId, ...] | None) -> Mapping[StoreId, Fraction]:
    """What the next stage takes from the stores if `people` leave on it. None: whoever would go now. A party that is out is in the facts."""
    from ..cards import goes_now, state_of  # deferred: cards -> here
    if card.id not in _BY_PARTY.of(town.plan.catalogue, lambda: _by_party(town.plan.catalogue)) or state_of(town.economy, card.id).trip:
        return _takes(town, card, ())
    if people is None:
        people = trip.people if (trip := goes_now(town, card)) else ()
    return _takes(town, card, people)


@once
def _takes(town: Town, card: Card, people: tuple[PersonId, ...]) -> Mapping[StoreId, Fraction]:
    """The card's inputs, and for a card priced in points, roots for what its clay and its bed don't make up of the price today, rounded up
    once (EN88)."""
    facts = town.facts.supposing({(Fact.SENT, card.id): frozenset(str(p) for p in people), (Fact.PARTY, card.id): len(people)}) if people else town.facts
    out = stewed(town, card.id, price(card, facts))
    if card.id not in town.plan.catalogue.priced_in_points or (found := price_of(town, card.id)) is None:
        return out
    loads = loads_in(town, card.id, CLAY, int(out.get(CLAY, Fraction(0)) * QUANTITY_SCALE))
    roots = ceil(found[1] - _grown(town, card.id) - sum(worth(town, CLAY, loads=n) or 0 for n in range(loads)))
    return {**out, ROOTS: out.get(ROOTS, Fraction(0)) + roots} if roots > 0 else out


def could_take(catalogue: Catalogue, card: Card) -> frozenset[StoreId]:
    """Every store that `takes` could ever have for the card, whatever holds."""
    stores = frozenset(store for case in card.inputs for store in case.value)
    return stores.union([MEALS] if STRIPS in stores else [], [ROOTS] if card.id in catalogue.priced_in_points else [])


def first_load(catalogue: Catalogue) -> Move | None:
    """The take of clay in the scene that pays the first run. None for a catalogue without it."""
    paid = catalogue.effects.get(FIRST_GOODS)
    beats = (catalogue.beats[BeatId(str(name))] for fact, name in (paid.when.reads if paid else ()) if fact is Fact.SEEN)
    return next((m for beat in beats for m in beat.moves if m.takes and m.store == CLAY), None)


def first_goods(town: Town, card: CardId, went: Mapping[StoreId, int],
                move: Callable[[Town, Move], tuple[Economy, Mapping[StoreId, int]]]) -> tuple[Economy, Mapping[StoreId, int]]:
    """The first run's roots, once its load of clay has gone: the price's base less what that load was worth, or that share of a
    load's worth for part of one. It lowers the clay's worth as any load does."""
    found, first = price_of(town, card), worth(town, CLAY)
    assert found is not None and first is not None
    taken = -went.get(CLAY, 0)
    roots = ceil(found[0] - first * min(Fraction(1), Fraction(taken, _load(town, card, CLAY))))
    economy, paid = move(town, Move(ALWAYS, ROOTS, Fraction(roots), takes=True))
    return spent_on(town, card, {CLAY: taken}, economy), {**went, **paid}


def _load(town: Town, card: CardId, store: StoreId) -> int:
    """A load in engine units, as the rate that is said `per: used` has it. 0 while none acts."""
    said = _LOADS.of(town.plan.catalogue, lambda: tuple(e for e in town.plan.catalogue.effects.values() if e.on is On.SHOWN and e.per is Per.USED))
    for e in said:
        if CardTarget(card) in e.within and StoreTarget(store) in e.reaches and acts(town, e):
            return int(_amount(e) * QUANTITY_SCALE)
    return 0


def spent_on(town: Town, card: CardId, took: Mapping[StoreId, int], economy: Economy) -> Economy:
    """Each load that the card has just taken leaves the next one worth less."""
    worths = dict(economy.worths)
    for store, taken in took.items():
        if (loads := loads_in(town, card, store, taken)) and (left := worth(town, store, loads=loads)) is not None:
            worths[store] = put(ceil(left * WORTH_SCALE), economy.time)
    return replace(economy, worths=worths)


def _amount(effect: Effect) -> Fraction:
    assert isinstance(effect.amount, Fraction)
    return effect.amount


def _is_counted(effect: Effect) -> bool:
    return any(isinstance(t, StateTarget) for t in effect.each)


def _count(town: Town, effect: Effect) -> int:
    """How many there are of what it is `for` now. A card is one."""
    found = (town.facts.value((Fact.STATE, str(t.state))) for t in effect.each if isinstance(t, StateTarget))
    return prod(n if isinstance(n, int) else 0 for n in found)
