"""What a visit does to the economy, one change at a time: costs, gifts, scenes' gives and takes, and what the player has now been
shown (EN21, EN35). What comes in fills the store, then the open builds' piles, and what neither wants is over its room (EN55). How
much of it may come is `admitted`'s to say, for every way in."""
from collections.abc import Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ..design.cards import Card
from ..design.catalogue import Catalogue
from ..design.compile.heaps import on_heap
from ..design.conditions import ALWAYS, Fact
from ..design.effects import CardTarget, Effect, On, Per, StateTarget
from ..design.ids import WALK_ALONE, EffectId, alone
from ..design.records import Move
from ..design.scenes.moves import Held, comes_to
from ..design.until_change.same import Same
from ..engine.core.ids import CardId, StoreId
from ..engine.core.units import QUANTITY_SCALE
from .cardlife.odds import can_hurt
from .cardlife.sick import for_one, given
from .food import ATE, COOKED
from .hands.claims import owe
from .hands.hours import cost_in_hours
from .owners import kind
from .plan import AMOUNTS, POST_MEALS, town_stores
from .shares import Source, drawn_on, parted
from .state import CardState, Economy
from .limits.asked import SEASON
from .limits.floors import floor, spare
from .limits.kinds import off_loads
from .settling.signs import signed
from .limits.pools import POOLED, ash_turned, drawn_from, let_go, of_pools, open_to, pools, stands
from .limits.wood import in_dry_wood
from .cardlife.aside import with_an_end
from .cardlife.piles import wanting
from .stores import Town, acts, amount_in, amounts, cap, put, scaled, uses
from .went import back_home

type Moved = Mapping[StoreId, int]
_AGAIN: Same[frozenset[EffectId]] = Same()


def held(town: Town, store: StoreId) -> Held:
    """The room is the store's own and what the open builds' piles still want. A part of a store has none of its own."""
    there = amount_in(town.economy, store)
    return Held(there, max(0, cap(town, store) - there) + sum(n for (_, s), n in wanting(town).items() if s == store))


def in_piles(economy: Economy, store: StoreId) -> int:
    return sum(state.pile.get(store, 0) for state in economy.cards.values())


def goes_in(n: int, room: int | None, top: int, again: bool) -> int:
    """How much of the `n` that comes goes in (847). What comes once goes in whole. A load that comes again stops at the `room`,
    unless it is larger than the whole room, `top`: that goes in whole while there is any room at all."""
    return n if not again or room is None or room > 0 and n > top else min(n, room)


def admitted(town: Town, store: StoreId, n: int, again: bool) -> int:
    """`goes_in` for the store as it stands. What comes by the hour is not asked here: it stops at the room (settling/balance.py)."""
    return goes_in(n, held(town, store).room, cap(town, store), again)


def past_room(town: Town, store: StoreId, n: int, again: bool) -> bool:
    """Whether all of the `n` of a load goes into the store itself, past its room if need be (847): what the page says beforehand."""
    return not again or n > cap(town, store) and admitted(town, store, n, again) == n


def pays_again(catalogue: Catalogue) -> frozenset[EffectId]:
    """The pays of the cards that come again."""
    return _AGAIN.of(catalogue, lambda: frozenset(pay.id for card in catalogue.cards.values() if card.comes_again for pay, _ in card.pays))


def shift(town: Town, store: StoreId, by: int) -> Economy:
    """Below 0 for out of the store, never more than is there. All of a gift goes in: the room first, then the open builds' piles,
    and what is left over past the room."""
    laid = _laid_by(town, store, by) if by > 0 else None
    if laid is not None:
        town, by = laid
    economy, there = town.economy, amount_in(town.economy, store)
    kept = max(there, min(there + by, cap(town, store))) if by > 0 else there + by
    cards, over = dict(economy.cards), there + by - kept
    wants: dict[Source, Fraction] = {card: Fraction(n) for (card, s), n in wanting(town).items() if s == store}
    for source, share in parted(Fraction(over), wants, {}).items():
        card, more = CardId(source), min(over, -(-share.numerator // share.denominator))
        state = cards.get(card, CardState())
        cards[card] = replace(state, pile={**state.pile, store: state.pile.get(store, 0) + more})
        over -= more
    stores = {**economy.stores, store: put(kept + max(0, over), economy.time)}
    return replace(economy, stores={s: stores[s] for s in sorted(stores)}, cards=cards if by > 0 else economy.cards)


def _laid_by(town: Town, store: StoreId, by: int) -> tuple[Town, int]:
    """With what of a gift goes to the job that gathers the store, and what is left of it: half while something else draws on the store, else
    all (1100). What the store is short of its least stays there first, and so does the odd unit."""
    wants = with_an_end(town, wanting(town))
    if not any(s == store for _, s in wants) or (card := town.goes_to(town, wants, store)) is None:
        return town, by
    workers = town.workers(town)
    over = max(0, by - max(0, floor(town, store) - amount_in(town.economy, store)))
    some = min(wants[card, store], over // 2 if store in drawn_on(uses(town, workers), workers) else over)
    state = town.economy.cards.get(card, CardState())
    laid = replace(state, pile={**state.pile, store: state.pile.get(store, 0) + some})
    return replace(town, economy=replace(town.economy, cards={**town.economy.cards, card: laid})), by - some


def unlaid(town: Town, card: CardId, only: StoreId | None = None) -> Economy:
    """With what its pile held back in the stores, of `only` one store if it names one. It comes once, so it goes in whole, past
    the room if need be (856), and into no other card's pile (833)."""
    economy, state = town.economy, town.economy.cards[card]
    back = {store: n for store, n in state.pile.items() if only in (None, store)}
    stores = {**economy.stores, **{store: put(amount_in(economy, store) + n, economy.time) for store, n in back.items()}}
    cards = {**economy.cards, card: replace(state, pile={s: n for s, n in state.pile.items() if s not in back})}
    return replace(economy, stores={s: stores[s] for s in sorted(stores)}, cards=cards)


def move(town: Town, change: Move) -> tuple[Economy, Moved]:
    """Whoever asks for it has looked at its `when`."""
    count = 1 if change.each is None else town.facts.value((Fact.STATE, change.each))
    by = comes_to(change, held(town, change.store), count if isinstance(count, int) else 0)
    return shift(town, change.store, by), {change.store: by}


def pay(town: Town, effect: Effect) -> tuple[Economy, Moved]:
    """One firing of a cost or a gift. One that economy/owners.py has an item for comes to nothing until then."""
    effect = on_heap(effect, town.plan.catalogue.heaps)
    if effect.on is On.YIELD and POST_MEALS in town_stores(effect):
        return town.economy, {}  # EN161: the carts keep that store as it is.
    if effect.on not in AMOUNTS or not town_stores(effect):
        return claimed(town, effect), {}
    economy, moved = town.economy, dict[StoreId, int]()
    found = _firing(town, effect)
    if pool := drawn_from(town.plan.catalogue, effect.id):
        taken = sum(int(n * QUANTITY_SCALE) for _, n in found)
        economy = replace(economy, tallies={**economy.tallies, POOLED + pool.id: economy.tallies.get(POOLED + pool.id, 0) + taken})
    for store, n in found:
        now = replace(town, economy=economy)
        if n > 0:
            size = Fraction(admitted(now, store, int(n * QUANTITY_SCALE), effect.id in pays_again(town.plan.catalogue)), QUANTITY_SCALE)
        else:
            size = min(-n, Fraction(spare(now, store), QUANTITY_SCALE))
        economy, went = move(now, Move(ALWAYS, store, size, n < 0))
        moved |= went
    return economy, moved


def _firing(town: Town, effect: Effect) -> tuple[tuple[StoreId, Fraction], ...]:
    """What one firing comes to in each store, below 0 for out of it, before what is there or its room limits it."""
    effect = in_dry_wood(town, effect)
    if effect.on not in AMOUNTS or not town_stores(effect) or kind(effect):
        return ()
    if effect.per in (Per.EACH, Per.USED):
        counted = tuple(t for t in effect.each if isinstance(t, StateTarget)) if effect.per is Per.EACH else ()
        effect = replace(effect, each=counted)
    by = Fraction(1)
    for other in town.plan.on_pay.get(effect.id, ()):
        holds = ATE + effect.id in town.economy.tallies if other.id == COOKED else acts(_as_paid(town, other), other)
        holds = holds and (other.scope != WALK_ALONE or _walked_alone(town, other))
        by *= other.amount if holds and isinstance(other.amount, Fraction) else 1
    found = _left_of_load(town, effect, tuple((store, n * by) for store, n in amounts(town, effect)))
    if pool := drawn_from(town.plan.catalogue, effect.id):  # EN112: what the card says, or what it may still take.
        return tuple((store, min(n, Fraction(open_to(pool, effect, town.economy.tallies), QUANTITY_SCALE))) for store, n in found)
    return found


def _walked_alone(town: Town, rate: Effect) -> bool:
    """The walk it is on (`by_pay` leaves it that one) is out with the player alone, or was the last time."""
    walk = rate.each[0]
    assert isinstance(walk, CardTarget)
    state = town.economy.cards.get(walk.card)
    trip = state and (state.trip or state.last_trip)
    return bool(trip) and alone((*trip.people, *trip.along))


def _left_of_load(town: Town, pay: Effect, found: tuple[tuple[StoreId, Fraction], ...]) -> tuple[tuple[StoreId, Fraction], ...]:
    """What of a load is left for each store, once the needs that take from every load have had theirs."""
    takes = off_loads(town.plan.catalogue).get(pay.id)
    if not takes:
        return found
    off = dict[StoreId, Fraction]()
    for need in (e for e in takes if acts(town, e)):
        for store in town_stores(need):
            off[store] = off.get(store, Fraction(0)) + signed(need) * scaled(town, need, store)
    return tuple((store, left) for store, n in found if (left := max(Fraction(0), n + off.get(store, Fraction(0)))))


def _as_paid(town: Town, rate: Effect) -> Town:
    """A rate on a card itself is read as the card is when it pays, which is done: its row says beforehand what will come."""
    done = {(fact, str(t.card)): True for t in rate.reaches if isinstance(t, CardTarget) for fact in (Fact.BEGUN, Fact.DONE)}
    return replace(town, facts=town.facts.supposing(done)) if done else town


def price(town: Town, cost: tuple[Effect, ...]) -> Moved:
    """What `pay` takes out of each store for all of these, where there is enough. Each is rounded by itself, as it is paid."""
    total = dict[StoreId, int]()
    for store, n in (one for effect in cost for one in _firing(town, effect)):
        if n < 0:
            total[store] = total.get(store, 0) + int(-n * QUANTITY_SCALE)
    return total


def gain(town: Town, gifts: tuple[Effect, ...]) -> Moved:
    """What `pay` would put in each store for all of these, before anything limits it."""
    total = dict[StoreId, int]()
    for store, n in (one for effect in gifts for one in _firing(town, on_heap(effect, town.plan.catalogue.heaps))):
        if n > 0:
            total[store] = total.get(store, 0) + int(n * QUANTITY_SCALE)
    return total


def ends(town: Town, card: Card, stage: int) -> tuple[bool, int]:
    """Whether the stage that ends at `stage` is the card's last, and the stage it then stands at. A card that draws on a pool is
    done once it has taken all that it may, and one that the pool's rate is scoped to is not done before (EN112)."""
    for pay, _ in card.pays:
        if card.stages is not None and (pool := drawn_from(town.plan.catalogue, pay.id)):
            taken = sum(gain(town, (pay,) if town.facts.holds(pay.when) else ()).values())
            spent = taken >= open_to(pool, pay, town.economy.tallies)
            if spent or pool.scope == card.id:
                return spent, card.stages if spent else min(stage, card.stages - 1)
    return card.stages is None or stage >= card.stages, stage if card.between is None or card.stages is None else min(stage, card.stages)


def stops_short(town: Town, card: Card) -> bool:
    """Its last stage is done, somebody could be hurt by what comes, and no visit has let it go on (EN51)."""
    state = town.economy.cards.get(card.id, CardState())
    last = card.stages is None or state.stage + 1 >= card.stages
    return last and not state.held and can_hurt(card, state.chances)


def held_up(economy: Economy, card: CardId) -> Economy:
    return replace(economy, cards={**economy.cards, card: replace(economy.cards.get(card, CardState()), held=True, lit=False)})


def let_on(economy: Economy) -> Economy:
    """Somebody is looking: whatever stopped one step short can finish."""
    return replace(economy, cards={c: replace(s, lit=True) if s.held else s for c, s in economy.cards.items()})


def came_home_empty(town: Town, card: Card) -> Economy:
    """The stage found nothing over what its pay leaves in the pool (EN112): whoever went is home, and it is as if the stage had
    not been. Nothing is set and nothing is told."""
    state = town.economy.cards[card.id]
    economy = back_home(town.economy, (*state.trip.people, *state.trip.along)) if state.trip else town.economy
    after = replace(state, work=None, ends=None, trip=None, whole_day=False, paid={}, pays=None, lit=False)
    return replace(economy, cards={**economy.cards, card.id: after})


def refilled(town: Town) -> Economy:
    """At a turn into the Still each pool comes back to so many times what was left, as much as it holds at most. An emptied one
    stays empty. At a turn into the Clear each intake's count begins again, and what the ashed beds yield is kept until the next."""
    season = town.facts.value((Fact.STATE, SEASON))
    economy = replace(town.economy, tallies=ash_turned(town.plan.catalogue, town.economy, town.facts, season == "clear"))
    if season == "clear":
        return replace(economy, tallies=let_go(town.plan.catalogue, economy.tallies))
    if season != "still":
        return economy
    held, rates = pools(town.plan.catalogue), of_pools(town.plan.catalogue)
    for rate in rates:
        for pool in held:
            if rate.on is On.STORE and (rate.of, rate.within) == (pool.of, pool.within) and acts(town, rate):
                assert isinstance(rate.amount, Fraction) and isinstance(pool.amount, Fraction)
                most = int(pool.amount * QUANTITY_SCALE)
                back = min(most, int(stands(pool, economy.tallies) * rate.amount))
                economy = replace(economy, tallies={**economy.tallies, POOLED + pool.id: most - back})
    return economy


def claimed(town: Town, effect: Effect) -> Economy:
    """A cost or gift that is no amount in a store: hours owed from now (EN139), or days off somebody's sickness. Any other comes to
    nothing yet."""
    if cost_in_hours(effect):
        return owe(town, effect)
    return given(town.economy, effect) if for_one(effect) else town.economy


def show(economy: Economy, cards: tuple[CardId, ...]) -> Economy:
    """The first visit to show a card is the one that counts."""
    states = {card: economy.cards.get(card, CardState()) for card in cards}
    new = {card: replace(state, first_shown=economy.time) for card, state in states.items() if state.first_shown is None}
    return replace(economy, cards={**economy.cards, **new})


@dataclass(frozen=True)
class RaidsTold:
    """The line that tells the first `raids` of RaidState.untold has been on screen."""

    raids: int


def tell_raids(economy: Economy, raids: int) -> Economy:
    return replace(economy, raids=replace(economy.raids, untold=economy.raids.untold[raids:]))
