"""What is counted as it moves: a rate that can move only so much in all, what has been taken from a pool that cards draw down
(EN112), what takes a store's new stock as it comes (`draws`), and what a standing card makes of something that it counts down (format.md, "Rates" and `thins`)."""
from collections.abc import Callable, Mapping
from fractions import Fraction
from math import prod

from ...design.cards import Card
from ...design.conditions import Fact
from ...design.catalogue import Catalogue
from ...design.effects import CardTarget, Do, Effect, On, Per, StateTarget, StoreTarget
from ...design.facts import KeptFacts
from ...design.ids import EffectId, StateId
from ...design.parts.kept import Holder
from ...design.sum_index import item_key
from ...design.until_change.same import Same
from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..plan import Plan
from ..settling.counts import count_of
from ..settling.spans import moved
from ..shares import NONE, WHOLE, Line, Source, Use
from ..state import UNTOUCHED, Economy
from .kinds import reached, warms
from .later import LATER, town_stores

POOLED = "pool:"
"""A tally by rate: what it has moved of its `pool`, or what the cards of a pool have taken out of it."""
MADE = "made:"
"""A tally by standing card with `thins`: what it has made of the first thing it makes."""
ASHED, BEDDED = "ashed:", "bedded:"
"""Tallies by the rate of what an ashed bed yields, from a turn into the Clear to the next turn: the beds that got their full ash,
and the beds counted (EN165)."""
_INTAKES: Same[Mapping[Source, Effect]] = Same()
_SOWN: Same[frozenset[EffectId]] = Same()
_STANDING: Same[frozenset[EffectId]] = Same()
_WARMED: Same[tuple[Effect, ...]] = Same()
BEDS, LATE_BEDS = StoreId("beds"), StateTarget(StateId("late_beds"))
BEDS_STORE = StoreTarget(BEDS)
BEDS_GROWN = StateId("beds_grown")
"""Set as the Clear after the late beds were sown ends. From then on they are beds like any other."""


def intakes(catalogue: Catalogue) -> Mapping[Source, Effect]:
    """What takes a store's new stock for itself and leaves what was stored: so much in all, or so much `each` for what stands of
    another store. By rate."""
    return _INTAKES.of(catalogue, lambda: {e.id: e for e in catalogue.effects.values() if e.draws and e.id not in LATER})


def pool_left(plan: Plan, economy: Economy, facts: KeptFacts, source: Source) -> int | None:
    """What a rate with a `pool`, or an intake, can still move, in engine units. None for any other."""
    if effect := plan.pooled.get(EffectId(source)):
        assert effect.pool is not None
        most = plan.catalogue.effects[effect.pool].amount
        assert isinstance(most, Fraction)
        units = int(most * QUANTITY_SCALE)
    elif effect := intakes(plan.catalogue).get(source):
        assert isinstance(effect.amount, Fraction)
        units = int(effect.amount * (QUANTITY_SCALE if effect.per is Per.ONCE else
                                     sum(_planted(t.store, economy, facts) for t in effect.each if isinstance(t, StoreTarget))))
    else:
        return None
    return max(0, units - economy.tallies.get(POOLED + source, 0))


def _planted(store: StoreId, economy: Economy, facts: KeptFacts) -> int:
    """What an intake counts of a store, in engine units: of the beds, not those of `late_beds` until they have grown."""
    there = economy.stores[store].start_value if store in economy.stores else 0
    if store != BEDS or facts.value((Fact.STATE, BEDS_GROWN)):
        return there
    return max(0, there - count_of(LATE_BEDS, economy, facts) * QUANTITY_SCALE)


def taken_in(plan: Plan, economy: Economy, facts: KeptFacts, uses: list[Use], acting: Callable[[Effect], bool],
             over: Callable[[StoreId], bool]) -> list[Use]:
    """What each acting intake draws: as much as comes in of its store, so that what was stored stays. Nothing comes in to a store
    that holds more than its cap. One that fired as a single take, on a save from before it drew, has had its amount."""
    out: list[Use] = []
    for source, effect in intakes(plan.catalogue).items():
        if acting(effect) and source not in economy.spent and pool_left(plan, economy, facts, source) != 0:
            new = {store: sum((n for u in uses if not u.worked for s, n in u.makes if s == store), NONE) for store in town_stores(effect) if not over(store)}
            out.append(Use(source, tuple((store, n) for store, n in new.items() if n)))
    return [use for use in out if use.takes]


def counted_by(plan: Plan, line: Line) -> Fraction:
    """What of a line counts against its source's pool: what it brings in, and what an intake draws."""
    return -line.gets if line.source in intakes(plan.catalogue) else line.gets


def let_go(catalogue: Catalogue, tallies: Mapping[str, int]) -> Mapping[str, int]:
    """The tallies with the count of every intake that begins again at its start: one that is `once` in all never does."""
    counts = {POOLED + source for source, effect in intakes(catalogue).items() if effect.per is not Per.ONCE}
    return {name: n for name, n in tallies.items() if name not in counts}


def crops(catalogue: Catalogue) -> tuple[Effect, ...]:
    """What multiplies the yield of the beds that have been ashed."""
    return tuple(e for e in catalogue.effects.values() if e.on is On.YIELD and e.op is Do.TIMES and BEDS_STORE in e.each)


def of_sown(catalogue: Catalogue) -> frozenset[EffectId]:
    """The meals a day that sown beds make: each rate that adds them after a card that pays beds."""
    return _SOWN.of(catalogue, lambda: frozenset(
        e.id for e in catalogue.effects.values() if e.on is On.YIELD and e.op is Do.ADD and e.per is Per.DAY and e.after and e.after.card
        and StoreTarget(StoreId("meals")) in e.reaches and any(BEDS_STORE in pay.reaches for pay, _ in catalogue.cards[e.after.card].pays)))


def of_standing(catalogue: Catalogue) -> frozenset[EffectId]:
    """The meals a day that each stage of a card makes where it stands, with no beds of the town's among its pays (iii-6/r_kin_bed_food)."""
    return _STANDING.of(catalogue, lambda: frozenset(
        e.id for e in catalogue.effects.values() if e.on is On.YIELD and e.op is Do.ADD and e.per is Per.DAY and e.each and e.each == e.within
        and all(isinstance(t, CardTarget) for t in e.each) and StoreTarget(StoreId("meals")) in e.reaches) - of_sown(catalogue))


def ash_turned(catalogue: Catalogue, economy: Economy, facts: KeptFacts, clear: bool) -> Mapping[str, int]:
    """The tallies without the last Clear's share of ashed beds, and at a turn into the Clear with this one's."""
    out = {name: n for name, n in economy.tallies.items() if not name.startswith((ASHED, BEDDED))}
    for intake in (e for e in intakes(catalogue).values() if clear and BEDS_STORE in e.each):
        assert isinstance(intake.amount, Fraction)
        beds = _planted(BEDS, economy, facts) // QUANTITY_SCALE
        if full := min(beds, economy.tallies.get(POOLED + intake.id, 0) // int(intake.amount * QUANTITY_SCALE)):
            out |= {name + crop.id: n for crop in crops(catalogue) for name, n in ((ASHED, full), (BEDDED, beds))}
    return out


def warmed(catalogue: Catalogue) -> tuple[Effect, ...]:
    """What the working multiplies the meals of sown beds by, while it warms them."""
    return _WARMED.of(catalogue, lambda: tuple(w for e in catalogue.effects.values() if warms(e) and e.id not in LATER for w in reached(e)))


def of_the_beds(catalogue: Catalogue, effect: EffectId, tallies: Mapping[str, int], acting: Callable[[Effect], bool]) -> Fraction:
    """What the beds multiply a rate by, if they make it: the working's warmth, and of what each crop rate adds, the share of
    the beds that got their full ash, which is counted of the town's own beds alone."""
    sown = effect in of_sown(catalogue)
    if not sown and effect not in of_standing(catalogue):
        return WHOLE
    warmth = prod((w.amount for w in warmed(catalogue) if isinstance(w.amount, Fraction) and acting(w)), start=WHOLE)
    if not sown:
        return warmth
    return prod((1 + (crop.amount - 1) * Fraction(tallies[ASHED + crop.id], tallies[BEDDED + crop.id])
                 for crop in crops(catalogue) if ASHED + crop.id in tallies and isinstance(crop.amount, Fraction)), start=warmth)


def pools(catalogue: Catalogue) -> tuple[Effect, ...]:
    """What stands somewhere at so many at most, and the cards it is `within` draw it down."""
    return tuple(e for e in catalogue.effects.values() if e.on is On.CAP and e.held_in is Holder.POOL)


def of_pools(catalogue: Catalogue) -> tuple[Effect, ...]:
    """The pools, and what gives each back as a season turns."""
    held = pools(catalogue)
    back = (e for e in catalogue.effects.values() if e.on is On.STORE and e.op is Do.TIMES and e.per is Per.SEASON
            and any((e.of, e.within) == (pool.of, pool.within) for pool in held))
    return (*held, *back)


def drawn_from(catalogue: Catalogue, pay: EffectId) -> Effect | None:
    """The pool that a card's pay comes out of."""
    return next((pool for pool in pools(catalogue) for card in pool.within if isinstance(card, CardTarget)
                 for effect, _ in catalogue.cards[card.card].pays if effect.id == pay and effect.of == pool.of), None)


def stands(pool: Effect, tallies: Mapping[str, int]) -> int:
    """What is left in a pool, in engine units. One that nothing has been taken from is full."""
    assert isinstance(pool.amount, Fraction)
    return max(0, int(pool.amount * QUANTITY_SCALE) - tallies.get(POOLED + pool.id, 0))


def open_to(pool: Effect, pay: Effect, tallies: Mapping[str, int]) -> int:
    """What a card's pay may still take: what stands in the pool over what that pay `leaves`."""
    return max(0, stands(pool, tallies) - int((pay.leaves or 0) * QUANTITY_SCALE))


def out_of_reach(catalogue: Catalogue, card: Card, economy: Economy) -> bool:
    """Its pool holds no more than its pay leaves, however many stages are done. A party that is out on it comes home first."""
    return economy.cards.get(card.id, UNTOUCHED).trip is None and nothing_over(catalogue, card, economy.tallies)


def nothing_over(catalogue: Catalogue, card: Card, tallies: Mapping[str, int]) -> bool:
    """A pay of the card that leaves so many in its pool finds no more than that there."""
    return any((pool := drawn_from(catalogue, pay.id)) is not None and not open_to(pool, pay, tallies)
               for pay, _ in card.pays if pay.leaves is not None)


def tallied(plan: Plan, economy: Economy, facts: KeptFacts, lines: tuple[Line, ...], to: int) -> dict[str, int]:
    """The tallies once these lines have run from `since` to `to`. What a full store has no room for isn't moved, nor made."""
    out, since = dict(economy.tallies), economy.time
    for line in lines:
        if (got := counted_by(plan, line)) <= 0:
            continue
        if left := pool_left(plan, economy, facts, line.source):
            out[POOLED + line.source] = out.get(POOLED + line.source, 0) + min(left, moved(got, since, to))
        card = plan.catalogue.cards.get(CardId(line.source))
        if card and card.standing and card.standing.thins and line.store == card.standing.makes[0][0]:
            out[MADE + card.id] = out.get(MADE + card.id, 0) + moved(line.gets, since, to)
    return out


def left_standing(plan: Plan, tallies: Mapping[str, int], what: StateId) -> int | None:
    """How many are left of something that standing cards count down, never below none. None where nothing says how many there were."""
    began = [e.amount for e in plan.catalogue.effects.values() if e.op is Do.SET and item_key(e.of) == what and isinstance(e.amount, Fraction)]
    if not began:
        return None
    gone = sum(tallies.get(MADE + card.id, 0) // (each * QUANTITY_SCALE)
               for card in plan.standing if card.standing for name, each in card.standing.thins if name == what)
    return max(0, int(sum(began)) - gone)
