"""Event by event. Between two events every rate holds still, and what has moved by an instant is worked out from the rate and
the time since the save began, never from the time since the last look, so stopping anywhere on the way changes nothing."""
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ..design.cards import Card, Sets
from ..design.catalogue import Catalogue
from ..design.conditions import Facts, Name
from ..design.ids import StateId
from ..engine.core.ids import CardId, StoreId
from ..engine.core.state import Pause
from ..engine.core.units import QUANTITY_SCALE, RATE_SCALE
from .again import left, returned, taken_over
from .cardlife.away import let_go
from .cardlife.hurts import hurt_now
from .cardlife.parties import lasts_now, leaves_now
from .cards import finish, held_up, paces, started, state_of, stops_short, withdrawn
from .fires import fired
from .live import LiveFacts
from .measures import BAR_FULL, DUG, FULL, WEEK, Seen, counts, digging, last_work, turns
from .night import LIT, darkened, went_dark
from .hands.claims import left_of, on_owed, pace, worked
from .hands.mixes import latched, marks, order_now
from .hands.people import hands_now, room_now
from .plan import plan_of
from .settling.balance import table
from .shares import NONE, Held, Table, Use, Worker
from .state import CardState, Economy, Finished, Trip
from .bill.prices import at_once
from .limits.floors import backings_now
from .limits.held import how_held
from .limits.pools import POOLED, pool_left
from .skills.learning import lifted, practised, turns_at
from .stores import (Backing, Town, amount_in, cap, is_out, lesser_heat_now, open_backings, put, uses, wanting)

type Asked = tuple[tuple[Use, ...], tuple[Worker, ...], Mapping[StoreId, Held], Mapping[CardId, Fraction]]
KEPT = 12
ROUNDS = 8
"""A count can change a rate and the rate a count. Past this many turns at one instant the last answer stands."""


@dataclass(frozen=True)
class Asks:
    """The seams, so that a test can put somebody to work before the item that does so is there."""

    workers: Callable[[Town], tuple[Worker, ...]] = hands_now
    backings: Callable[[Town], tuple[Backing, ...]] = backings_now
    leaves: Callable[[Town, Card], Trip | None] = leaves_now
    lasts: Callable[[Town, Card, Trip], int | None] = lasts_now
    lesser_heat: Callable[[Town], bool] = lesser_heat_now
    order: Callable[[Town], tuple[Card, ...]] = order_now
    billed: Callable[[Town], Mapping[StoreId, Fraction]] = at_once


NOW = Asks()


@dataclass(frozen=True)
class Instant:
    """All that holds from here to the next event."""

    town: Town
    table: Table
    caps: Mapping[StoreId, int]
    wants: Mapping[tuple[CardId, StoreId], int]
    full: frozenset[StoreId]
    filled: frozenset[StoreId]
    """Those that something in town fills, at whatever pace."""
    workers: tuple[Worker, ...]
    owed: Mapping[int, Fraction]
    """Hands on each of Economy.claims that is being worked off."""


def moved(rate: Fraction, since: int, to: int) -> int:
    """Engine units at `rate` items an hour. Spans add up exactly wherever they are cut."""
    return math.floor(rate * RATE_SCALE * to) - math.floor(rate * RATE_SCALE * since)


def reaches(rate: Fraction, since: int, by: int) -> int | None:
    """The first second at which `moved` is `by` or past it, None when the rate goes the other way."""
    a_second = rate * RATE_SCALE
    target = by + math.floor(a_second * since)
    if rate > 0 and by > 0:
        return math.ceil(target / a_second)
    if rate < 0 and by < 0:
        return math.floor((target + 1) / a_second) + 1
    return None


class Loop:
    def __init__(self, economy: Economy, catalogue: Catalogue, facts: Facts, asks: Asks = NOW) -> None:
        self.asks, self.plan = asks, plan_of(catalogue)
        self.live = LiveFacts(self.plan, facts)
        self.economy = economy
        self.settled: list[tuple[Asked, Table]] = []
        """The last answers. Most events change nothing that the hands and stores settle by."""
        self.sets: tuple[Sets, ...] = ()
        """Settings that fell, for the story to put before anything else moves."""
        self.afresh: tuple[Name, ...] = ()
        """What a card that started afresh, went over to another or sent its people out has changed. The facts must be read again."""
        self.turned = False
        """One of the `watched` counts has changed, for the story to see before anything else moves."""
        self.left: tuple[Name, ...] = ()
        """Who has gone out on what since the facts were read. The loop's own facts have it already."""
        self._last: tuple[object, Instant] | None = None
        """The last instant that nothing more came of, and `live.stands` then. It holds for that very economy until a fact changes."""

    def _left(self, begun: Economy) -> None:
        for card, state in begun.cards.items():
            if state.trip and state_of(self.economy, card).trip is None:
                self.left += self.live.gone(card, state.trip.people)

    def now(self) -> Instant:
        """At dusk the lamps' oil is read too, against every lamp that is set to burn."""
        at = self._settled()
        if self.economy.time == self.economy.dusk and not went_dark(self.economy):
            self.live.count({state: False for state in LIT & self.plan.measured})
            self.economy = darkened(self._at().town)
            at = self._settled()
        return at

    def _settled(self) -> Instant:
        """Settles the counts with the rates that read them, and writes down who has run short and what is full."""
        if self._last and self._last[0] is self.live.stands and self._last[1].town.economy is self.economy:
            return self._last[1]
        at = self._at()
        for _ in range(ROUNDS):
            told = self.live.count(counts(Seen(at.town, at.table, at.full, at.workers)))
            noted = _noted(at)
            if not told and noted == self.economy:
                self._last = self.live.stands, at
                break
            self.economy = noted
            at = self._at()
        if self.live.counts.get(BAR_FULL) and BAR_FULL not in self.economy.tallies:
            self.economy = replace(self.economy, tallies={**self.economy.tallies, BAR_FULL: 1})
            at = replace(at, town=replace(at.town, economy=self.economy))
        return at

    def _at(self) -> Instant:
        town = Town(self.economy, self.plan, self.live, self.asks.workers, self.asks.backings, self.asks.leaves, self.asks.lasts,
                    self.asks.lesser_heat, self.asks.order, self.asks.billed)
        workers = town.workers(town)
        running, wants = uses(town, workers), wanting(town)
        behind = {b.reserve for b in open_backings(town)}
        stores = {s for u in running for s, _ in (*u.takes, *u.makes)} | self.economy.stores.keys() | {s for _, s in wants} | behind
        caps = {s: cap(town, s) for s in sorted(stores)}
        held = how_held(town, wants, caps)
        full = frozenset(s for s, how in held.items() if how.full and not how.wanted_by)
        filled = frozenset(s for u in running for s, _ in u.makes)
        return Instant(town, self._table((running, workers, held, room_now(town, workers))), caps, wants, full, filled, workers, on_owed(workers))

    def _table(self, asked: Asked) -> Table:
        for known, found in self.settled:
            if known == asked:
                return found
        found = table(*asked)
        self.settled = [(asked, found), *self.settled[:KEPT - 1]]
        return found

    def run(self, to: int, watched: frozenset[StateId] | None = None, seen: Callable[[Instant], None] | None = None) -> Finished | None:
        """`watched` has the counts that the story settles by. With it given, the loop stops as one of them changes and as a party leaves,
        for the story to look. Without, nobody is listening. `seen` is shown every instant on the way."""
        self.now()
        before = {state: self.live.counts[state] for state in (watched or frozenset()) & self.live.counts.keys()}
        while True:
            at = self.now()
            if seen is not None:
                seen(at)
            self.turned = any(self.live.counts[state] != value for state, value in before.items())
            if self.turned:
                return None
            taught = lifted(replace(at.town, economy=fired(at.town)))
            if (paid := hurt_now(replace(at.town, economy=taught))) != self.economy:
                self.economy = paid
                continue
            for change in (returned, taken_over, let_go):
                self.economy, self.afresh = change(at.town)
                if self.afresh:
                    return None
                at = replace(at, town=replace(at.town, economy=self.economy))
            self.economy, self.sets = withdrawn(at.town)
            if self.sets:
                return None
            if (begun := started(at.town)) != self.economy:
                self._left(begun)
                self.afresh = () if watched is None else left(self.economy, begun)
                self.economy = begun
                if self.afresh:
                    return None
                continue
            done = next_finish(at)
            if self.economy.time == to and not (done and done[0] == to):
                return None
            until: int = min([to, *events(at), *([done[0]] if done else list[int]())])
            self.economy = after(at, until)
            if done and done[0] == until:
                there, card = replace(at.town, economy=self.economy), self.plan.catalogue.cards[done[1]]
                if stops_short(there, card):
                    self.economy = held_up(self.economy, card.id)
                    continue
                self.economy, told = finish(there, card)
                return told


def next_finish(at: Instant) -> tuple[int, CardId] | None:
    """When the next stage finishes at these rates, and whose. `steps.run` rolls for what comes of it."""
    economy = at.town.economy
    due = [(state.ends, card) for card, state in economy.cards.items() if state.ends is not None and not state.held]
    due += [(economy.time, card) for card, state in economy.cards.items() if state.held and state.lit]
    for card, (hands, left) in paces(at.town, at.table.hands).items():
        when = reaches(hands / RATE_SCALE, economy.time, left) if left else economy.time
        due += [(when, card)] if when is not None else []
    return min(due, default=None)


def events(at: Instant) -> list[int]:
    """Every instant at which a rate or a count could change."""
    economy = at.town.economy
    out: list[int | None] = [economy.dusk]
    marked = [*turns(Seen(at.town, at.table, at.full, at.workers)), *marks(economy)]
    for store, rate in at.table.rates.items():
        there = amount_in(economy, store)
        lines = [at.caps[store] + (there > at.caps[store]), *([at.caps[store] - _an_hour(at, store)] if store in economy.parted else []),
                 *(p.resume_at for p in economy.pauses if p.store == store), *(m for s, m in marked if s == store),
                 *(math.ceil(b.floor * QUANTITY_SCALE) + 1 for b in open_backings(at.town) if b.reserve == store)]
        out += [reaches(rate, economy.time, (mark if rate > 0 else mark - 1) - there) for mark in lines]
        out.append(reaches(rate, economy.time, -there))
    out += [reaches(rate, economy.time, at.wants[key]) for key, rate in at.table.piles.items()]
    out += [reaches(x.gets, economy.time, left) for x in at.table.lines if (left := pool_left(at.town.plan, economy.tallies, x.source)) and x.gets > 0]
    for (card, store), left in at.wants.items():
        more = left - amount_in(economy, store)
        out += [reaches(rate, economy.time, more) for rate in (at.table.rates.get(store, NONE), at.table.piles.get((card, store), NONE))]
    out += [reaches(pace(hands), economy.time, left_of(economy.claims[n])) for n, hands in at.owed.items()]
    out += [reaches(pace, economy.time, left) for pace, left in turns_at(at.town, at.table.each)]
    out += [case.ends for case in economy.cases]
    out += [since + WEEK for name, since in economy.tallies.items() if name.startswith(FULL)]
    return [when for when in out if when is not None and when > economy.time]


def after(at: Instant, to: int) -> Economy:
    economy = at.town.economy
    stores = dict(economy.stores)
    for store in {*stores, *at.table.rates}:
        there = amount_in(economy, store)
        value = there + moved(at.table.rates.get(store, NONE), economy.time, to)
        stores[store] = put(max(0, min(value, max(there, at.caps[store]))), to)
    tallies = dict(economy.tallies)
    for line in at.table.lines:
        if (left := pool_left(at.town.plan, economy.tallies, line.source)) and line.gets > 0:
            tallies[POOLED + line.source] = tallies.get(POOLED + line.source, 0) + min(left, moved(line.gets, economy.time, to))
    cards = dict(economy.cards)
    for (card, store), rate in at.table.piles.items():
        state = cards.get(card, CardState())
        more = min(at.wants[card, store], moved(rate, economy.time, to))
        cards[card] = replace(state, pile={**state.pile, store: state.pile.get(store, 0) + more})
    for card, (hands, left) in paces(at.town, at.table.hands).items():
        state = cards[card]
        assert state.work is not None
        done = min(left, moved(hands / RATE_SCALE, economy.time, to))
        cards[card] = replace(state, work=replace(state.work, start_value=state.work.start_value + done))
    claims = tuple(c for n, claim in enumerate(economy.claims) if (c := worked(claim, moved(pace(at.owed.get(n, NONE)), economy.time, to), at.town.plan.awaiting, to)))
    if to > economy.time and digging(at.town.plan, at.table):
        tallies[DUG] = economy.dusk
    return replace(economy, time=to, stores={s: stores[s] for s in sorted(stores)}, cards=cards, claims=claims,
                   skills=practised(at.town, at.table.each, to), tallies=tallies, last_work=last_work(at, to))


def _noted(at: Instant) -> Economy:
    """Who lives off what comes in, since when each store has been full, and which rules a store has set off."""
    economy = at.town.economy
    short = [pause for store in at.caps if is_out(at.town, store) for pause in _paused(at, store)]
    parted = {store for store in at.caps if _parted(at, store, any(p.store == store for p in short))}
    tallies = {n: t for n, t in economy.tallies.items() if not n.startswith(FULL)}
    tallies |= {FULL + s: economy.tallies.get(FULL + s, economy.time) for s in sorted(at.full)}
    return replace(economy, pauses=tuple(short), tallies=tallies, days=latched(economy), parted=frozenset(parted))


def _an_hour(at: Instant, store: StoreId) -> int:
    """What everything that draws on a store takes in an hour at the pace it asks, or the whole store if that is less."""
    return min(at.caps[store], math.ceil(-sum((x.want for x in at.table.lines if x.store == store and x.want < 0), NONE) * QUANTITY_SCALE))


def _parted(at: Instant, store: StoreId, dry: bool) -> bool:
    """Whether the cards at a store keep to their parts as it moves off empty or off full. They would else start with its first drop
    and be stopped by the next. What is left in one that nothing here fills any more is used.
    Whether what fills it happens to stand still is no reason: two stores could then stop and start each other each second."""
    rate, there, top = at.table.rates.get(store, NONE), amount_in(at.town.economy, store), at.caps[store]
    if store in at.town.economy.parted and 0 < there < top:
        return store in at.filled and (dry or there >= top - _an_hour(at, store))
    held = any(abs(x.gets) < abs(x.want) for x in at.table.lines if x.store == store)
    return held and (there == 0 and dry and rate > 0 or there >= top and rate < 0)


def _paused(at: Instant, store: StoreId) -> list[Pause]:
    """They all start again together, at an hour's worth for the pace they ask, or at a full store if that is less."""
    lines = [line for line in at.table.lines if line.store == store and line.want < 0]
    before = any(p.store == store for p in at.town.economy.pauses)
    again = _an_hour(at, store)
    there = amount_in(at.town.economy, store)
    if there >= again or there and not before:
        return []
    return [Pause(CardId(line.source), store, again) for line in sorted(lines, key=lambda line: line.source)]
