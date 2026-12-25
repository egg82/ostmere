"""Event by event. Between two events every rate holds still, and what has moved by an instant is worked out from the rate and
the time since the save began, never from the time since the last look, so stopping anywhere on the way changes nothing."""
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from fractions import Fraction
from functools import partial

from ..design.cards import Card, Sets
from ..design.catalogue import Catalogue
from ..design.conditions import Facts, Name
from ..design.ids import StateId
from ..engine.core.ids import CardId, StoreId
from ..engine.core.units import QUANTITY_SCALE
from .again import left, returned, taken_over
from .cardlife.away import let_go
from .cardlife.hurts import hurt_now
from .cardlife.parties import lasts_now, leaves_now
from .cardlife.repeats import Seen as SeenBar, asked, begun as bar_begun, earlier, ends_before, next_begun, with_bars
from .cards import finish, held_up, paces, state_of, stops_short, withdrawn
from .fires import fired
from .live import LiveFacts
from .measures import BAR_FULL, DUG, FULL, WEEK, Seen, counts, digging, last_work, turns
from .nights.night import LIT, darkened, went_dark
from .hands.called import begins, counted, full_at, marks, moving_turns
from .hands.claims import left_of, on_owed, worked
from .hands.mixes import order_now
from .hands.people import hands_now, room_now
from .hands.times import worked_at
from .plan import plan_of
from .settling.day import a_day
from .settling.instant import Instant as Instant, an_hour, noted
from .settling.spans import moved, reaches
from .settling.tables import settled_by
from .shares import NONE, Worker
from .state import CardState, Economy, Finished, Trip
from .bill.prices import at_once
from .limits import cellar
from .limits.floors import backings_now
from .limits.held import how_held
from .limits.pools import pool_left, tallied
from .limits.rooms import running_now
from .skills.learning import lifted, practised, turns_at
from .stores import (Backing, Town, amount_in, cap, lesser_heat_now, open_backings, put, wanting)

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


class Loop:
    def __init__(self, economy: Economy, catalogue: Catalogue, facts: Facts, asks: Asks = NOW, bar: SeenBar | None = None,
                 watched: frozenset[StateId] | None = None) -> None:
        """`watched` as in `run`, which must be given the same."""
        self.asks, self.plan = asks, plan_of(catalogue)
        self.unread = frozenset[StateId]() if watched is None else self.plan.for_the_story - watched
        self.live = LiveFacts(self.plan, facts)
        self.economy = economy
        self.sets: tuple[Sets, ...] = ()
        """Settings that fell, for the story to put before anything else moves."""
        self.afresh: tuple[Name, ...] = ()
        """What a card that started afresh, went over to another or sent its people out has changed. The facts must be read again."""
        self.turned = False
        """One of the `watched` counts has changed, for the story to see before anything else moves."""
        self.stood: tuple[Name, ...] = ()
        """The stages of the standing cards that hands have come to since the loop began. The loop's own facts have them already."""
        self._looked = 0
        """How many of `stood` a `run` has stopped for."""
        self.left: tuple[Name, ...] = ()
        """Who has gone out on what since the facts were read. The loop's own facts have it already."""
        self._last: tuple[object, Instant] | None = None
        """The last instant that nothing more came of, and `live.stands` then. It holds for that very economy until a fact changes."""
        self.bar = bar
        """The bar that has just ended, while it may come round again."""
        self.earlier: tuple[Finished, ...] = ()
        """The finishes of the bars that `run` took in one step with the last one."""
        self._turns: list[int] = []
        """When something that was read since then, as the hands were free, would turn at the rates of that bar."""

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
            told = self.live.count(counts(Seen(at.town, at.table, at.full, at.workers, at.day, at.unread)))
            new = noted(at)
            self.stood += self.live.stood(tuple(c for c, s in new.cards.items() if s.stage and not state_of(self.economy, c).stage))
            if not told and new == self.economy:
                self._last = self.live.stands, at
                break
            self.economy = new
            at = self._at()
        if self.live.counts.get(BAR_FULL) and BAR_FULL not in self.economy.tallies:
            self.economy = replace(self.economy, tallies={**self.economy.tallies, BAR_FULL: 1})
            at = replace(at, town=replace(at.town, economy=self.economy))
        return at

    def _at(self) -> Instant:
        town = Town(self.economy, self.plan, self.live, self.asks.workers, self.asks.backings, self.asks.leaves, self.asks.lasts,
                    self.asks.lesser_heat, self.asks.order, self.asks.billed)
        workers = town.workers(town)
        running, wants = running_now(town, workers), wanting(town)
        behind = {b.reserve for b in open_backings(town)}
        stores = {s for u in running for s, _ in (*u.takes, *u.makes)} | self.economy.stores.keys() | {s for _, s in wants} | behind
        caps = {s: cap(town, s) for s in sorted(stores)}
        held = how_held(town, wants, caps)
        full = frozenset(s for s, how in held.items() if how.full and not how.wanted_by)
        filled = frozenset(s for u in running for s, _ in u.makes)
        of = running, workers, held, room_now(town, workers)
        day = partial(a_day, town, of, settled_by)
        at = Instant(town, settled_by(of), caps, wants, full, filled, workers, on_owed(workers), day, self.unread)
        self._passes(at)
        return at

    def _passes(self, at: Instant) -> None:
        if self.bar is None:
            return
        if at.town.economy.stores != self.bar.then.stores:
            self.bar = None
            return
        there = self.bar.moving(at)
        self._turns += [*crossings(there), *asked(there)]

    def run(self, to: int, watched: frozenset[StateId] | None = None, seen: Callable[[Instant], None] | None = None) -> Finished | None:
        """`watched` has the counts that the story settles by. With it given, the loop stops as one of them changes and as a party leaves,
        for the story to look. Without, nobody is listening. `seen` is shown every instant on the way."""
        self.now()
        before = {state: self.live.counts[state] for state in (watched or frozenset()) & self.live.counts.keys()}
        while True:
            at = self.now()
            if seen is not None:
                seen(at)
            if watched is not None and len(self.stood) > self._looked:
                self._looked = len(self.stood)
                return None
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
            if (begun := begins(at.town, at.table)) != self.economy:
                self._left(begun)
                self.afresh = () if watched is None else left(self.economy, begun)
                self.economy = begun
                if self.afresh:
                    return None
                continue
            finishes = finishes_at(at)
            done = min(finishes, default=None)
            if self.economy.time == to and not (done and done[0] == to):
                return None
            ends = self._moves(at, [to, *events(at), *(when for when, _ in finishes)], seen is None)
            if done and done[0] <= ends[-1]:
                there, card = replace(at.town, economy=self.economy), self.plan.catalogue.cards[done[1]]
                if stops_short(there, card):
                    self.economy = held_up(self.economy, card.id)
                    continue
                self.economy, told = finish(there, card)
                self.earlier = earlier(told, ends)
                return told

    def _moves(self, at: Instant, stops: list[int], repeats: bool) -> list[int]:
        """To the first of `stops`, or by as many bars of the pattern as end before anything else. When each of them ended."""
        ends, was = [min(stops)], self.bar
        bar = bar_begun(at) if repeats else None
        if bar is not None:
            stops.remove(bar.ends)
            if was and was.again(bar, at, self.live.counts):
                ends = ends_before(bar, at.town.economy, min(*stops, *self._turns)) or ends
        economy = after(at, ends[-1])
        self.economy = with_bars(bar, economy, len(ends) - 1) if bar and len(ends) > 1 else economy
        self._turns = []
        self.bar = SeenBar(bar, at.table, dict(self.live.counts), next_begun(bar, self.economy)) if bar and ends[-1] < min(stops) else None
        return ends


def finishes_at(at: Instant) -> list[tuple[int, CardId]]:
    """When the stage under way of each card finishes at these rates. `steps.run` rolls for what comes of it."""
    economy = at.town.economy
    due = [(state.ends, card) for card, state in economy.cards.items() if state.ends is not None and not state.held]
    due += [(economy.time, card) for card, state in economy.cards.items() if state.held and state.lit]
    for card, (hands, left) in paces(at.town, at.table.hands).items():
        when = reaches(hands, economy.time, left) if left else economy.time
        due += [(when, card)] if when is not None else []
    return due


def events(at: Instant) -> list[int]:
    """Every instant at which a rate or a count could change."""
    ends = full_at(at.town, at.table.each)
    return crossings(at) if ends is None else [*crossings(at), ends]


def crossings(at: Instant) -> list[int]:
    """The same, but for the end of the bar of a line."""
    economy = at.town.economy
    out: list[int | None] = [economy.dusk]
    marked = [*turns(Seen(at.town, at.table, at.full, at.workers, at.day, at.unread)), *marks(at.town)]
    out += [*cellar.turns(at.town, at.table), *moving_turns(at.town, at.table)]
    packed = cellar.left(at.town) is not None
    for store, rate in at.table.rates.items():
        there = amount_in(economy, store)
        lines = [*([] if packed and store in cellar.BOTH else [at.caps[store] + (there > at.caps[store])]), *([at.caps[store] - an_hour(at, store)] if store in economy.parted else []),
                 *(p.resume_at for p in economy.pauses if p.store == store), *(m for s, m in marked if s == store),
                 *(math.ceil(b.floor * QUANTITY_SCALE) + 1 for b in open_backings(at.town) if b.reserve == store)]
        out += [reaches(rate, economy.time, (mark if rate > 0 else mark - 1) - there) for mark in lines]
        out.append(reaches(rate, economy.time, -there))
    out += [reaches(rate, economy.time, at.wants[key]) for key, rate in at.table.piles.items()]
    out += [reaches(x.gets, economy.time, left) for x in at.table.lines if (left := pool_left(at.town.plan, economy.tallies, x.source)) and x.gets > 0]
    for (card, store), left in at.wants.items():
        more = left - amount_in(economy, store)
        out += [reaches(rate, economy.time, more) for rate in (at.table.rates.get(store, NONE), at.table.piles.get((card, store), NONE))]
    out += [reaches(hands, economy.time, left_of(economy.claims[n])) for n, hands in at.owed.items()]
    out += [reaches(pace, economy.time, left) for pace, left in turns_at(at.town, at.table.each)]
    out += [*(case.ends for case in economy.cases)]
    out += [since + WEEK for name, since in economy.tallies.items() if name.startswith(FULL)]
    return [when for when in out if when is not None and when > economy.time]


def after(at: Instant, to: int) -> Economy:
    economy = at.town.economy
    was = {s: amount_in(economy, s) for s in sorted({*economy.stores, *at.table.rates})}
    amounts = {s: there + moved(at.table.rates.get(s, NONE), economy.time, to) for s, there in was.items()}
    cellar.held_to(at.town, was, amounts, at.caps)
    tallies = tallied(at.town.plan, economy.tallies, at.table.lines, economy.time, to) | worked_at(at.town, at.table.each, to)
    cards = dict(economy.cards)
    for (card, store), rate in at.table.piles.items():
        state = cards.get(card, CardState())
        more = min(at.wants[card, store], moved(rate, economy.time, to))
        cards[card] = replace(state, pile={**state.pile, store: state.pile.get(store, 0) + more})
    for card, (hands, left) in paces(at.town, at.table.hands).items():
        state = cards[card]
        assert state.work is not None
        done = min(left, moved(hands, economy.time, to))
        cards[card] = replace(state, work=replace(state.work, start_value=state.work.start_value + done))
    claims = tuple(c for n, claim in enumerate(economy.claims) if (c := worked(claim, moved(at.owed.get(n, NONE), economy.time, to), at.town.plan.awaiting, to)))
    if to > economy.time and digging(at.town.plan, at.table):
        tallies[DUG] = economy.dusk
    return replace(counted(at.town, at.table.each, to), time=to, stores={s: put(n, to) for s, n in amounts.items()}, cards=cards, claims=claims,
                   skills=practised(at.town, at.table.each, to), tallies=tallies, last_work=last_work(at, to))
