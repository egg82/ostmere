"""What holds of the stores now: what fills and draws on them, their caps, the piles that open builds hold (EN35) and which of
them live off what comes in (EN56)."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from fractions import Fraction
from functools import cached_property
from math import prod

from ..design.cards import Card
from ..design.catalogue import Catalogue
from ..design.conditions import Atom, Condition, Fact, Op
from ..design.effects import CrewTarget, Do, Effect, On, Per, StoreTarget, Target
from ..design.evaluate import first
from ..design.facts import KeptFacts
from ..design.ids import PLAYER, ConsumerId, EffectId, PersonId
from ..design.until_change.same import Same
from ..engine.core.ids import CardId, StoreId
from ..engine.core.segments import Segment
from ..engine.core.units import QUANTITY_SCALE
from .bill.lines import stopped
from .cardlife.sick import nobody_left
from .hands.gives import an_hour, shared
from .loads.lying import draws_on, works
from .limits.pools import of_the_beds, out_of_reach, pool_left, taken_in
from .needs.felt import by_hand, filling, with_work
from .limits.kinds import CART_DAYS, less_given, multiplies, stays_dark
from .limits.later import town_stores
from .limits.spared import spared
from .plan import HOURS, Plan
from .nights.counted import rest_of_deep
from .settling.counts import HAULERS, count_of, hauling, less_tank_fed, unwaited
from .settling.signs import signed
from .skills.tops import faster
from .shares import NONE, WHOLE, Source, Use, Worker
from .stages import between
from .state import CardState, Economy, Queued, Trip

OPENS_WITH = Fraction(36)
"""What a store holds before a rate says otherwise (content/reset/sheets/format.md, "Rates")."""
EATS = Fraction(1, 4)
"""Meals an hour for each mouth (the same, "Standing cards")."""
NO_CAP = 10 ** 18
"""In engine units. The cap of a store that has none: more than it can ever hold."""
MOUTHS, MEALS, DRY_WOOD, LAMP_OIL = ConsumerId("game:mouths"), StoreId("meals"), StoreId("dry_wood"), StoreId("lamp_nights")
SHARE_A_CELLAR = MEAT, STRIPS = StoreId("meat"), StoreId("smoked_strips")
"""One for one, under the cellar's cap on the first (format.md, "Rates"). No field of the cap's record names the second."""
POT_STANDS: Condition = Atom(Fact.STAGE, "cook_pot", Op.AT_LEAST, 1)
"""Nobody eats from the pot, and it can't be empty, before its first hand-hour (i-1, `no_meal`)."""
_AT_HAND, _ACTING = Same[frozenset[CardId]](), Same[dict[EffectId, bool]]()


@dataclass(frozen=True)
class Backing:
    """A reserve that makes up what an empty store can't give, down to its floor (EN124)."""

    source: EffectId
    store: StoreId
    reserve: StoreId
    floor: Fraction


@dataclass(frozen=True)
class Town:
    """The economy at one instant, with everything that is asked of the rest of the game about it."""
    economy: Economy
    plan: Plan
    facts: KeptFacts
    workers: Callable[["Town"], tuple[Worker, ...]]
    backings: Callable[["Town"], tuple[Backing, ...]]
    leaves: Callable[["Town", Card], Trip | None]
    lasts: Callable[["Town", Card, Trip], int | None]
    lesser_heat: Callable[["Town"], bool]
    order: Callable[["Town"], tuple[Card, ...]]
    billed: Callable[["Town"], Mapping[StoreId, Fraction]]
    cant_start: Callable[["Town", Queued], bool]
    takes: Callable[["Town", Card], Mapping[StoreId, Fraction]]
    goes_to: Callable[["Town", Mapping[tuple[CardId, StoreId], int], StoreId], CardId | None]

    @cached_property
    def asked(self) -> Mapping[StoreId, Fraction]:
        """Every store's cap reads it, and it takes a look at every card."""
        return _asked(self)

    @cached_property
    def at_hand(self) -> frozenset[CardId]:
        """The cards whose `when` holds, and those that somebody is out on, which stay open when it stops."""
        holding = _AT_HAND.of(self.facts.stands, lambda: frozenset(c.id for c in self.facts.holding(self.plan.gated_cards)))
        return holding.union(card for card, state in self.economy.cards.items() if state.trip is not None)

    @cached_property
    def builds(self) -> tuple[Card, ...]:
        """Builds on screen that are between stages. One that `needs` something else first still fills its pile (EN20)."""
        return tuple(c for c in self.plan.builds if c.id in self.at_hand
                     and between(self.economy.cards.get(c.id, CardState()), c) and not shut(self, c))

    @cached_property
    def stopped(self) -> frozenset[str]:
        """Rates and cards that an unpaid line of the season's bill keeps from counting."""
        return stopped(self.economy.unpaid, self.plan.catalogue)


def shut(town: Town, card: Card) -> bool:
    """Another card has taken it over, it is for the sick and they have all had it, or its pool has nothing for it (EN112)."""
    return out_of_reach(town.plan.catalogue, card, town.economy) or nobody_left(town.economy, card) or any(town.facts.holds(when) for when in town.plan.catalogue.taken_by.get(card.id, ()))


def number_of(town: Town, each: tuple[Target, ...]) -> Fraction:
    """How many there are now of what a rate counts."""
    from .placing.on_crew import Crews  # deferred: on_crew -> town_mixes -> mixes -> stores
    return sum((Fraction(len(hauling(town.economy, town.plan.catalogue)) if t == HAULERS else Crews(town).heads(t.crew) if isinstance(t, CrewTarget)
                         else count_of(t, town.economy, town.facts)) for t in each), NONE) if each else WHOLE


def mouths(town: Town) -> int:
    """Everybody in town, less those out on a job that feeds them. A crew's places that nobody is named for add no one: the sheets
    fill them from the roster."""
    if not town.facts.holds(POT_STANDS):
        return 0
    fed = {who for card, state in town.economy.cards.items() if state.trip and card in town.plan.feeding for who in (*state.trip.people, *state.trip.along)}
    fed |= _fed_on_the_haul(town)
    return sum(person not in fed and (person == PLAYER or bool(first(cases, town.facts.holds)))
               for person, cases in town.plan.catalogue.people.items())


def _fed_on_the_haul(town: Town) -> frozenset[PersonId]:
    """The haulers, while a rate gives them their own to eat and there is some of it."""
    out = hauling(town.economy, town.plan.catalogue)
    eats = out and any(HAULERS in e.each and acts(town, e) and not any(is_out(town, s) for s in town_stores(e)) for e in town.plan.even)
    return out if eats else frozenset()


def acts(town: Town, effect: Effect) -> bool:
    """It holds, and nothing that holds has taken over (EN5). An unpaid line of the bill is not among the facts."""
    known = {} if town.economy.unpaid else _ACTING.of(town.facts.stands, dict[EffectId, bool])
    return known[effect.id] if effect.id in known else known.setdefault(effect.id, stands(town, effect) and not any(stands(town, e) for e in town.plan.overruled.get(effect.id, ())))


def stands(town: Town, effect: Effect) -> bool:
    return effect.id not in town.stopped and town.facts.holds(effect.when)


def acts_now(town: Town, effect: Effect) -> bool:
    """The same, but one that is `per: night` only in the dark."""
    return acts(town, effect) and (effect.per is not Per.NIGHT or town.economy.time >= town.economy.dusk)


def cut(town: Town, effect: Effect, days: bool = False) -> Fraction:
    """What multiplies it by name: each acting rate that has it in `cuts`. `days` asks those of `cart_days` alone, which leave amounts be."""
    name = effect.id.partition("@")[0]  # A saving that goes by how far the working reaches is `rate@gets` (limits/kinds.reached).
    return prod((o.amount for o in town.plan.scaling if name in o.cuts and (StoreTarget(CART_DAYS) in o.reaches) is days and isinstance(o.amount, Fraction) and acts(town, o)), start=WHOLE)


def scaled(town: Town, effect: Effect, store: StoreId) -> Fraction:
    """What multiplies what a rate moves of a store: the rates that name it, and those without `cuts` that reach it, and what the beds do."""
    found = (o.amount for o in town.plan.scaling if multiplies(o, effect, store) and isinstance(o.amount, Fraction) and acts(town, o))
    return prod(found, start=cut(town, effect) * of_the_beds(town.plan.catalogue, effect.id, town.economy.tallies, lambda w: acts(town, w)))


def amounts(town: Town, effect: Effect) -> tuple[tuple[StoreId, Fraction], ...]:
    """What goes into each store for one `per` of the effect, below 0 for out of it."""
    fed = less_tank_fed(effect, town.economy, town.facts)
    each = (number_of(town if fed is town.facts else replace(town, facts=fed), effect.each) - unwaited(effect, fed)) * signed(effect)
    return rest_of_deep(town.economy, effect.scope, less_given(town.plan.catalogue, effect, ((t.store, each * scaled(town, effect, t.store)) for t in effect.reaches if isinstance(t, StoreTarget)), lambda g: acts(town, g)))


def by_night(town: Town, effect: Effect) -> tuple[tuple[StoreId, Fraction], ...]:
    """What of a NIGHT's amounts runs evenly through the dark: all but what comes in."""
    if stays_dark(effect, town.facts, town.economy.tallies, town.economy.dusk):
        return ()
    return tuple((s, n) for s, n in amounts(town, effect) if n < 0 or effect.id in spared(town.plan.nightly))


def tonight(town: Town, store: StoreId) -> dict[Source, Fraction]:
    """What each thing that burns by night wants of a store for one whole night, below 0 for what it spares."""
    return {e.id: -n for e in town.facts.holding(town.plan.gated_nightly) if acts(town, e) for s, n in by_night(town, e) if s == store}


def uses(town: Town, workers: tuple[Worker, ...]) -> tuple[Use, ...]:
    out: list[Use] = []
    for effect in (*town.facts.holding(town.plan.gated_even), *(town.facts.holding(town.plan.gated_nightly) if town.economy.time >= town.economy.dusk else ())):
        if acts(town, effect) and pool_left(town.plan, town.economy, town.facts, effect.id) != 0:
            flows = by_night(town, effect) if effect.per is Per.NIGHT else amounts(town, effect)
            hourly = [(s, n / HOURS[effect.per]) for s, n in flows]
            out.append(Use(effect.id, tuple((s, -n) for s, n in hourly if n < 0), tuple((s, n) for s, n in hourly if n > 0),
                           spares=effect.on is On.NEED or effect.id in spared(town.plan.nightly)))
    out += filling(town.plan.catalogue.needs, town.facts, {u.source for u in out}, town.economy.pauses)
    has_a_share = {card for worker in workers for plan in worker.plans for card in plan}
    out += [use for card in town.facts.holding(town.plan.gated_standing) if (use := line_use(town, card, card.id in has_a_share))]
    out = with_work(out, {card: made for card, rates in town.plan.catalogue.by_hand.items()
                          if (made := by_hand(e for e in rates if acts(town, e)))}, {card.id for card in town.plan.standing})
    out += taken_in(town.plan, town.economy, town.facts, out, lambda e: acts(town, e), lambda s: amount_in(town.economy, s) > cap(town, s))
    eaten = mouths(town) * EATS
    return (*(u for u in out if u.takes or u.makes), *((Use(MOUTHS, ((MEALS, eaten),)),) if eaten else ()))


def line_use(town: Town, card: Card, has_a_share: bool) -> Use | None:
    """What one hand-hour does, or an hour of a card that works by itself, which is never given a share. `by_itself` is of the first
    thing it makes, and what else it makes comes with it. `takes` is for each of the first."""
    work = card.standing
    assert work is not None
    by_itself = (work.by_itself or NONE) / work.makes[0][1] if work.makes else NONE
    pace = by_itself or (WHOLE if has_a_share else NONE)
    if not pace or not works(town.economy.stores, card) or not town.facts.holds(card.when) or work.retired_by is not None and town.facts.holds(work.retired_by):
        return None
    rates = tuple(e for e in town.plan.on_card.get(card.id, ()) if acts_now(town, e))
    made, given = an_hour(work, rates)
    first_made = made[work.makes[0][0]] if work.makes else NONE
    pace *= WHOLE if by_itself else faster(card, town.facts, town.economy.skills, town.plan.catalogue.effects)
    takes, makes = {s: n * pace * first_made for s, n in draws_on(card)}, {s: n * pace for s, n in given.items() if n}
    moves = {**takes, **makes}
    for effect in town.plan.with_use.get(card.id, ()):
        if acts(town, effect):
            count = sum((moves.get(t.store, NONE) for t in effect.each if isinstance(t, StoreTarget)), NONE)
            for store, n in amounts(town, replace(effect, each=())):
                if n:
                    side = makes if n > 0 else takes
                    came = shared(store, n * count, rates) if n > 0 and effect.on is On.YIELD else abs(n) * count
                    side[store] = side.get(store, NONE) + came
    return Use(card.id, tuple(takes.items()), tuple(makes.items()), not by_itself, carries=(work.makes[0][0], work.out_of) if work.out_of else None)


def cap(town: Town, store: StoreId) -> int:
    """In engine units. The store's own room and the cellar's, and never less than the largest single cost asked of the store now
    (format.md, "Rates"). All that the season's bill can take at once is one cost too."""
    if store in town.plan.uncapped and store not in town.plan.caps:
        return NO_CAP
    beside = [other for other in SHARE_A_CELLAR if other != store] if store in SHARE_A_CELLAR else []
    taken = sum((max(NONE, Fraction(amount_in(town.economy, s), QUANTITY_SCALE) - own_room(town, s)) for s in beside), NONE)
    held = own_room(town, store) + max(NONE, cellar_room(town, store) - taken)
    return int(max(held, town.asked.get(store, NONE)) * QUANTITY_SCALE)


def own_room(town: Town, store: StoreId) -> Fraction:
    return room_by(town, town.plan.caps.get(store, ()), OPENS_WITH)


def cellar_room(town: Town, store: StoreId) -> Fraction:
    """All that the cellar holds of it on top of the store's own, whatever is there now."""
    return room_by(town, town.plan.cellar.get(SHARE_A_CELLAR[0] if store in SHARE_A_CELLAR else store, ()), NONE)


def room_by(town: Town, caps: tuple[Effect, ...], opens: Fraction) -> Fraction:
    """The most that any of them sets, then what adds to it and multiplies it."""
    told = [e for e in caps if acts(town, e)]
    of = {op: [e.amount for e in told if e.op is op and isinstance(e.amount, Fraction)] for op in Do}
    held = max(of[Do.SET], default=opens) + sum(of[Do.ADD], NONE) - sum(of[Do.TAKE], NONE)
    for by in of[Do.TIMES]:
        held *= by
    return held


def _asked(town: Town) -> Mapping[StoreId, Fraction]:
    """The largest that one stage of an open build, or one answer to an open question, takes of each store."""
    single = [town.takes(town, card) for card in town.builds] + [town.billed(town)]
    for question in town.plan.catalogue.questions.values():
        for answer in question.answers if town.facts.value((Fact.OPEN, question.id)) else ():
            cost: dict[StoreId, Fraction] = {}
            for effect in first(answer.cost, town.facts.holds) or ():
                for target in effect.reaches:
                    if isinstance(target, StoreTarget) and isinstance(effect.amount, Fraction):
                        cost[target.store] = cost.get(target.store, NONE) + effect.amount
            single.append(cost)
    out: dict[StoreId, Fraction] = {}
    for price_of in single:
        for store, n in price_of.items():
            out[store] = max(out.get(store, NONE), n)
    return out


def amount_in(economy: Economy, store: StoreId) -> int:
    return economy.stores[store].start_value if store in economy.stores else 0


def stocked(economy: Economy, catalogue: Catalogue) -> Economy:
    """With each heap it lacks at its `start`, as a new town has and as a save from before the heap was written gets it."""
    lacking = {name: put(heap.start * QUANTITY_SCALE, economy.time) for name, heap in catalogue.heaps.items() if name not in economy.stores}
    if not lacking:
        return economy
    stores = {**economy.stores, **lacking}
    return replace(economy, stores={s: stores[s] for s in sorted(stores)})


def put(amount: int, time: int) -> Segment:
    """The save keeps how much there is. How fast it changes is worked out, never saved."""
    return Segment(time, amount, 0)


def is_short(economy: Economy, store: StoreId) -> bool:
    """Empty, or not yet holding an hour's worth again since it was (format.md, "Standing cards"). What a gift leaves there below
    that is used all the same, at the full pace."""
    return amount_in(economy, store) == 0 or any(p.store == store for p in economy.pauses)


def is_out(town: Town, store: StoreId) -> bool:
    """Short, with nothing behind it (EN124)."""
    return is_short(town.economy, store) and all(b.store != store for b in open_backings(town))


def open_backings(town: Town) -> tuple[Backing, ...]:
    return tuple(b for b in town.backings(town) if amount_in(town.economy, b.reserve) > b.floor * QUANTITY_SCALE)
