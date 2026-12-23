"""What holds of the stores now: what fills and draws on them, their caps, the piles that open builds hold (EN35) and which of
them live off what comes in (EN56)."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from fractions import Fraction
from functools import cached_property

from ..design.cards import Card
from ..design.conditions import Atom, Condition, Fact, Facts, Op
from ..design.effects import CardTarget, Do, Effect, On, Per, StateTarget, StoreTarget, Target
from ..design.evaluate import first
from ..design.ids import PLAYER, ConsumerId, EffectId, StateId
from ..engine.core.ids import CardId, StoreId
from ..engine.core.segments import Segment
from ..engine.core.units import QUANTITY_SCALE
from .cardlife.sick import nobody_left
from .hands.gives import an_hour
from .plan import HOURS, Plan, signed, town_stores
from .shares import NONE, WHOLE, Held, Source, Use, Worker
from .stages import between, price
from .state import CardState, Economy, Trip

OPENS_WITH = Fraction(36)
"""What a store holds before a rate says otherwise (content/reset/sheets/format.md, "Rates")."""
EATS = Fraction(1, 4)
"""Meals an hour for each mouth (the same, "Standing cards")."""
POOLED = "pool:"
"""A tally by rate: what it has moved of its `pool`."""
NO_CAP = 10 ** 18
"""In engine units. The cap of a store that has none: more than it can ever hold."""
MOUTHS, MEALS, DRY_WOOD, LAMP_OIL = ConsumerId("game:mouths"), StoreId("meals"), StoreId("dry_wood"), StoreId("lamp_nights")
POT_STANDS: Condition = Atom(Fact.STAGE, "cook_pot", Op.AT_LEAST, 1)
"""Nobody eats from the pot, and it can't be empty, before its first hand-hour (i-1, `no_meal`)."""
EMPTY: Mapping[StoreId, StateId] = {DRY_WOOD: StateId("wood_out"), StoreId("charwood"): StateId("charwood_out"),
                                    StoreId("fat"): StateId("no_fat")}
"""The state that says each of these is empty. Its `goes_out` is what goes out, and in which order (EN56)."""
FED_LAST: Mapping[StoreId, tuple[EffectId, ...]] = {LAMP_OIL: tuple(EffectId(name) for name in (
    "iv-7/r_road_plain_oil", "iv-7/r_carry_oil", "iv-7/r_beacon_oil", "iv-7/r_lodge_plain_oil", "v-3/r_crew_lit_oil"))}
"""What has only what all the others leave of an empty store: the lamps of the road north (EN129). No field in the sheets tells them
from the town's."""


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
    facts: Facts
    workers: Callable[["Town"], tuple[Worker, ...]]
    backings: Callable[["Town"], tuple[Backing, ...]]
    leaves: Callable[["Town", Card], Trip | None]
    lasts: Callable[["Town", Card, Trip], int | None]
    lesser_heat: Callable[["Town"], bool]
    order: Callable[["Town"], tuple[Card, ...]]

    @cached_property
    def asked(self) -> Mapping[StoreId, Fraction]:
        """Every store's cap reads it, and it takes a look at every card."""
        return _asked(self)


def lesser_heat_now(town: Town) -> bool:
    """The held working gives the forge only its lesser need. Never yet: item S3 brings the working's feeds (EN58)."""
    return False


def shut(town: Town, card: Card) -> bool:
    """Another card has taken it over, or it is for the sick and they have all had it."""
    return nobody_left(town.economy, card) or any(town.facts.holds(when) for when in town.plan.catalogue.taken_by.get(card.id, ()))


def leaves_now(town: Town, card: Card) -> Trip | None:
    """The party that goes out on a card as its stage could start, None while nobody does. Nobody goes yet: item E5 picks them
    from the card's `next_party`, or `if_empty` where nobody has to be sent, with the settings as they are now
    (economy/cards.py, `set_now`)."""
    return None


def lasts_now(town: Town, card: Card, trip: Trip) -> int | None:
    """Seconds the next stage takes a party that is out, None when it is worked by the hour. None yet: item E5 shares
    `hours_out` over the stages."""
    return None


def walked_now(town: Town, card: Card, food: Mapping[StoreId, int]) -> Mapping[StoreId, int]:
    """What a party takes as it leaves, in engine units by store, once walked strips stand in for plain ones (EN111): as many as it
    would have taken of plain ones, and where fewer are left, those and plain strips for the rest. It still counts as a walk on
    walked meat. As it is for now: item S4 brings the walked strips."""
    return food


def backings_now(town: Town) -> tuple[Backing, ...]:
    """The reserve behind the pot (EN124)."""
    return tuple(Backing(e.id, store, e.out_of, Fraction(floor(town, e.out_of), QUANTITY_SCALE))
                 for e in town.plan.draws if e.out_of and acts(town, e) for store in town_stores(e))


def floor(town: Town, store: StoreId) -> int:
    """In engine units. The least a store is drawn down to (format.md, "Rates")."""
    return max((int(e.amount * QUANTITY_SCALE) for e in town.plan.floors.get(store, ()) if isinstance(e.amount, Fraction) and acts(town, e)),
               default=0)


def spare(town: Town, store: StoreId) -> int:
    """What a cost or a need can take. A scene's takes go by what is there: the working on the wolves is one, and may go under."""
    return max(0, amount_in(town.economy, store) - floor(town, store))


def pool_left(town: Town, source: Source) -> int | None:
    """What a rate with a `pool` can still move, in engine units. None for one without."""
    if (effect := town.plan.pooled.get(EffectId(source))) is None:
        return None
    assert effect.pool is not None
    most = town.plan.catalogue.effects[effect.pool].amount
    assert isinstance(most, Fraction)
    return max(0, int(most * QUANTITY_SCALE) - town.economy.tallies.get(POOLED + source, 0))


def number_of(town: Town, each: tuple[Target, ...]) -> Fraction:
    """How many there are now of what a rate counts. Crews (item E5), and what only the game counts (`Measured`, with the item
    that owes each), come to none, so their rates stand still until then."""
    if not each:
        return WHOLE
    count = NONE
    for target in each:
        if isinstance(target, StateTarget):
            count += _whole(town.facts.value((Fact.STATE, target.state)))
        elif isinstance(target, CardTarget):
            count += _whole(town.facts.value((Fact.STAGE, target.card)))
    return count


def _whole(value: object) -> int:
    return value if isinstance(value, int) else 0


def mouths(town: Town) -> int:
    """Everybody in town. Item E5 takes off those out on a job that feeds them, and adds the crews nobody names."""
    if not town.facts.holds(POT_STANDS):
        return 0
    return sum(person == PLAYER or bool(first(cases, town.facts.holds)) for person, cases in town.plan.catalogue.people.items())


def acts(town: Town, effect: Effect) -> bool:
    """It holds, and nothing that holds has taken over (EN5)."""
    return town.facts.holds(effect.when) and not any(town.facts.holds(e.when) for e in town.plan.overruled.get(effect.id, ()))


def acts_now(town: Town, effect: Effect) -> bool:
    """The same, but one that is `per: night` only in the dark."""
    return acts(town, effect) and (effect.per is not Per.NIGHT or town.economy.time >= town.economy.dusk)


def scaled(town: Town, effect: Effect, store: StoreId) -> Fraction:
    """What multiplies a need: every rate that reaches the store, but for one with a scope the need isn't in, and one that
    leaves it alone (EN127)."""
    by = WHOLE
    if effect.on is On.NEED:
        for other in town.plan.scaling:
            reaches = StoreTarget(store) in other.reaches and effect.id not in other.skips
            if reaches and (not other.within or set(other.within) & set(effect.within)) and acts(town, other):
                assert isinstance(other.amount, Fraction)
                by *= other.amount
    return by


def amounts(town: Town, effect: Effect) -> tuple[tuple[StoreId, Fraction], ...]:
    """What goes into each store for one `per` of the effect, below 0 for out of it."""
    each = number_of(town, effect.each) * signed(effect)
    return tuple((t.store, each * scaled(town, effect, t.store)) for t in effect.reaches if isinstance(t, StoreTarget))


def by_night(town: Town, effect: Effect) -> tuple[tuple[StoreId, Fraction], ...]:
    """What of a NIGHT's amounts runs evenly through the dark: all but what comes in. A need below none is what another is spared."""
    return tuple((s, n) for s, n in amounts(town, effect) if n < 0 or effect.on is On.NEED)


def tonight(town: Town, store: StoreId) -> dict[Source, Fraction]:
    """What each thing that burns by night wants of a store for one whole night, below 0 for what it spares."""
    return {e.id: -n for e in town.plan.nightly if acts(town, e) for s, n in by_night(town, e) if s == store}


def uses(town: Town, workers: tuple[Worker, ...]) -> tuple[Use, ...]:
    out: list[Use] = []
    for effect in (*town.plan.even, *(town.plan.nightly if town.economy.time >= town.economy.dusk else ())):
        if acts(town, effect) and pool_left(town, effect.id) != 0:
            flows = by_night(town, effect) if effect.per is Per.NIGHT else amounts(town, effect)
            hourly = [(s, n / HOURS[effect.per]) for s, n in flows]
            out.append(Use(effect.id, tuple((s, -n) for s, n in hourly if n < 0), tuple((s, n) for s, n in hourly if n > 0),
                           spares=effect.on is On.NEED))
    has_a_share = {card for worker in workers for plan in worker.plans for card in plan}
    out += [use for card in town.plan.standing if (use := _worked(town, card, card.id in has_a_share))]
    eaten = mouths(town) * EATS
    return (*(u for u in out if u.takes or u.makes), *((Use(MOUTHS, ((MEALS, eaten),)),) if eaten else ()))


def _worked(town: Town, card: Card, has_a_share: bool) -> Use | None:
    """What one hand-hour does, or an hour of a card that works by itself, which is never given a share. `by_itself` is of the first
    thing it makes, and what else it makes comes with it. `takes` is for each of the first."""
    work = card.standing
    assert work is not None
    by_itself = (work.by_itself or NONE) / work.makes[0][1] if work.makes else NONE
    pace = by_itself or (WHOLE if has_a_share else NONE)
    if not pace or not town.facts.holds(card.when) or work.retired_by is not None and town.facts.holds(work.retired_by):
        return None
    made, given = an_hour(work, tuple(e for e in town.plan.on_card.get(card.id, ()) if acts_now(town, e)))
    first = made[work.makes[0][0]] if work.makes else NONE
    takes, makes = {s: n * pace * first for s, n in work.takes}, {s: n * pace for s, n in given.items() if n}
    moves = {**takes, **makes}
    for effect in town.plan.with_use.get(card.id, ()):
        if acts(town, effect):
            count = sum((moves.get(t.store, NONE) for t in effect.each if isinstance(t, StoreTarget)), NONE)
            for store, n in amounts(town, replace(effect, each=())):
                if n:
                    side = makes if n > 0 else takes
                    side[store] = side.get(store, NONE) + abs(n) * count
    return Use(card.id, tuple(takes.items()), tuple(makes.items()), not by_itself)


def cap(town: Town, store: StoreId) -> int:
    """In engine units. The store's own room and the cellar's, and never less than the largest single cost asked of the store now
    (format.md, "Rates"). The season's bill is one cost too: item E10."""
    if store in town.plan.uncapped:
        return NO_CAP
    held = _room(town, town.plan.caps.get(store, ()), OPENS_WITH) + _room(town, town.plan.cellar.get(store, ()), NONE)
    return int(max(held, town.asked.get(store, NONE)) * QUANTITY_SCALE)


def _room(town: Town, caps: tuple[Effect, ...], opens: Fraction) -> Fraction:
    """The most that any of them sets, then what adds to it and multiplies it."""
    told = [e for e in caps if acts(town, e)]
    of = {op: [e.amount for e in told if e.op is op and isinstance(e.amount, Fraction)] for op in Do}
    held = max(of[Do.SET], default=opens) + sum(of[Do.ADD], NONE) - sum(of[Do.TAKE], NONE)
    for by in of[Do.TIMES]:
        held *= by
    return held


def _asked(town: Town) -> Mapping[StoreId, Fraction]:
    """The largest that one stage of an open build, or one answer to an open question, takes of each store."""
    single = [price(card, town.facts) for card in open_builds(town)]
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


def open_builds(town: Town) -> list[Card]:
    """Builds on screen that are between stages. One that `needs` something else first still fills its pile (EN20)."""
    return [c for c in town.plan.builds if between(state := town.economy.cards.get(c.id, CardState()), c)
            and not shut(town, c) and (state.trip is not None or town.facts.holds(c.when))]


def wanting(town: Town) -> Mapping[tuple[CardId, StoreId], int]:
    """What each open build's pile still wants of its next stage, in engine units."""
    out: dict[tuple[CardId, StoreId], int] = {}
    for card in open_builds(town):
        pile = town.economy.cards.get(card.id, CardState()).pile
        for store, n in price(card, town.facts).items():
            if (left := int(n * QUANTITY_SCALE) - pile.get(store, 0)) > 0:
                out[card.id, store] = left
    return out


def amount_in(economy: Economy, store: StoreId) -> int:
    return economy.stores[store].start_value if store in economy.stores else 0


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


def how_held(town: Town, wants: Mapping[tuple[CardId, StoreId], int], caps: Mapping[StoreId, int]) -> dict[StoreId, Held]:
    behind: dict[StoreId, tuple[Source, StoreId]] = {b.store: (b.source, b.reserve) for b in open_backings(town)}
    out: dict[StoreId, Held] = {}
    for store, top in caps.items():
        there, parted, dry = amount_in(town.economy, store), store in town.economy.parted, is_short(town.economy, store)
        out[store] = Held(there >= top, there == 0 or parted and dry, there >= top or parted and not dry, there > top,
                          tuple(card for card, s in wants if s == store), behind.get(store),
                          town.economy.orders.splits.get(store, {}), first_out(town, store), FED_LAST.get(store, ()))
    return out


def first_out(town: Town, store: StoreId) -> tuple[str, ...]:
    state = town.plan.catalogue.states.get(EMPTY[store]) if store in EMPTY else None
    listed = first(state.goes_out, town.facts.holds) if state else None
    return tuple(one for named in listed or () for one in (named, *town.plan.beside.get(named, ())))
