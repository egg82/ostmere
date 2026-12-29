"""Event by event. Between two events every rate holds still, and what has moved by an instant is worked out from the rate and
the time since the save began, never from the time since the last look, so stopping anywhere on the way changes nothing."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ..design.cards import Card, Sets
from ..design.catalogue import Catalogue
from ..design.conditions import Facts, Name
from ..design.ids import StateId
from ..engine.core.ids import CardId, StoreId
from .again import left, returned, taken_over
from .cardlife.away import let_go
from .cardlife.hurts import hurt_now, rising
from .cardlife.parties import lasts_now, leaves_now, repaced
from .cardlife.repeats import Seen as SeenBar, asked, begun as bar_begun, earlier, ends_before, next_begun, with_bars
from .cardlife.rounds import GO_ON, Over as Over, unnoticed
from .cardlife.comes_round import coming
from .cards import finish, state_of, withdrawn
from .changes import came_home_empty, held_up, stops_short
from .working.feeding import added
from .fires import fired
from .live import LiveFacts
from .measures import BAR_FULL, Seen, counts
from .nights.lamps import LIT, darkened, went_dark, way_taken
from .hands.called import begins, full_at
from .hands.claims import on_owed
from .hands.heads import cant_start, fed_lacks
from .hands.mixes import order_now
from .hands.people import hands_now
from .plan import plan_of
from .settling.alike import Known, Settled, rested
from .settling.day import Days
from .settling.instant import Instant as Instant, noted
from .settling.moving import after as after, crossings, finishes_at
from .settling.tables import settled_by
from .shares import Worker
from .state import Economy, Finished, Queued, Trip
from .bill.prices import at_once
from .limits.floors import backings_now
from .limits.held import how_held
from .limits.rooms import room_now, running_now
from .limits.runs import takes
from .nights.guards import pins_down
from .limits.pelts import combed
from .limits.pools import nothing_over
from .skills.learning import lifted
from .cardlife.aside import goes_to
from .cardlife.piles import wanting
from .stores import (Backing, Town, cap, open_backings)

ROUNDS = 8
"""A count can change a rate and the rate a count. Past this many turns at one instant the last answer stands."""


def lesser_heat_now(town: Town) -> bool:
    """The held working gives the forge only its lesser need. Never yet: item S3 brings the working's feeds (EN58)."""
    return False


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
    cant_start: Callable[[Town, Queued], bool] = cant_start
    goes_to: Callable[[Town, Mapping[tuple[CardId, StoreId], int], StoreId], CardId | None] = goes_to


NOW = Asks()


class Loop:
    def __init__(self, economy: Economy, catalogue: Catalogue, facts: Facts, asks: Asks = NOW, over: Over | None = None,
                 watched: frozenset[StateId] | None = None) -> None:
        """`watched` as in `run`, which must be given the same."""
        self.asks, self.plan = asks, plan_of(catalogue)
        self.unread = frozenset[StateId]() if watched is None else self.plan.for_the_story - watched
        self._facts, self._rested = facts, rested(facts, self.plan, asks, self.unread)
        self._lent = self._rested.like(economy)
        """How an earlier loop came to rest, while this one stands on it. Its facts are changed by nobody."""
        self.live = self._lent[0] if self._lent else LiveFacts(self.plan, facts)
        self._began, self._new = False, self._lent is None
        """Whether anything has settled yet, and whether what settles does so from nothing."""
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
        self.over = over
        self.settled = Settled([self._lent[1]] if self._lent else [])
        self.bar = over.bar if over else None
        """The bar that has just ended, while it may come round again."""
        self.earlier: tuple[Finished, ...] = ()
        """The finishes of the bars that `run` took in one step with the last one, and of those it went on from."""
        self._turns: list[int] = []
        """When something that was read since then, as the hands were free, would turn at the rates of that bar."""

    def _left(self, begun: Economy) -> None:
        self._own()
        for card, state in begun.cards.items():
            was = state_of(self.economy, card)
            if state.trip and was.trip is None:
                self.left += self.live.gone(card, state.trip.people)
            if state.begun and not was.begun:
                names = self.live.began((card,))
                self.stood += names if card in self.plan.catalogue.awaited else ()

    def _own(self) -> None:
        """Before the facts change: they may be another loop's by now."""
        if self._lent:
            self.live, self._lent = self.live.copy(), None

    def now(self) -> Instant:
        """At dusk the lamps' oil is read too, against every lamp that is set to burn."""
        at = self._settled()
        if self.economy.time == self.economy.dusk and not went_dark(self.economy):
            self._own()
            self.live.count({state: False for state in LIT & self.plan.measured})
            self.economy = darkened(self._at().town)
            at = self._settled()
        return at

    def _settled(self) -> Instant:
        """Settles the counts with the rates that read them, and writes down who has run short and what is full."""
        if self._last and self._last[0] is self.live.stands and self._last[1].town.economy is self.economy:
            return self._last[1]
        if self.bar is None and (known := self.settled.like(self.economy, self.live.stands)) is not None:
            self.economy, self._last = known.town.economy, (self.live.stands, known)
            self._began = self._began or self._lent is not None
            return known
        self._afresh()
        self.settled.hit = None
        at, ways, begun = self._at(), list[tuple[Economy, Instant]](), (self.live.stands, self.stood)
        for _ in range(ROUNDS):
            ways.append((self.economy, at))
            told = self.live.count(counts(Seen(at.town, at.table, at.full, at.workers, at.day, at.unread)))
            new = combed(replace(at.town, economy=noted(at)))
            self.stood += self.live.stood(tuple(c for c, s in new.cards.items() if s.stage and not state_of(self.economy, c).stage))
            if not told and new == self.economy:
                self._last = self.live.stands, at
                if not (news := begun != (self.live.stands, self.stood)):
                    self.settled.keep(Known(self.live.stands, dict(self.live.counts), tuple(ways)))
                if self._new and not self.stood and self.bar is None and (BAR_FULL in self.economy.tallies or not self.live.counts.get(BAR_FULL)):
                    self._lent = self._rested.keep(self.live, Known(self.live.stands, dict(self.live.counts), tuple(ways[-1:]), news))
                break
            self.economy = new
            at = self._at()
        self._new = False
        if self.live.counts.get(BAR_FULL) and BAR_FULL not in self.economy.tallies:
            self.economy = replace(self.economy, tallies={**self.economy.tallies, BAR_FULL: 1})
            at = replace(at, town=replace(at.town, economy=self.economy))
        return at

    def _afresh(self) -> None:
        """Another loop's rest isn't this town's: it settles from nothing, as it would have, or goes on with facts of its own."""
        if self._lent and not self._began:
            self.live, self._lent, self._new = LiveFacts(self.plan, self._facts), None, True
            self.settled = Settled()
        self._began = True
        self._own()

    def _at(self) -> Instant:
        town = Town(self.economy, self.plan, self.live, self.asks.workers, self.asks.backings, self.asks.leaves, self.asks.lasts,
                    self.asks.lesser_heat, self.asks.order, self.asks.billed, self.asks.cant_start, takes, self.asks.goes_to)
        workers = town.workers(town)
        running, wants = running_now(town, workers), wanting(town)
        behind = {b.reserve for b in open_backings(town)}
        stores = {s for u in running for s, _ in (*u.takes, *u.makes)} | self.economy.stores.keys() | {s for _, s in wants} | behind
        caps = {s: cap(town, s) for s in sorted(stores)}
        held = how_held(town, wants, caps, running, workers)
        full = frozenset(s for s, how in held.items() if how.full and not how.wanted_by)
        filled = frozenset(s for u in running for s, _ in u.makes)
        of = running, workers, held, room_now(town, workers)
        day = Days(town, of, settled_by)
        at = Instant(town, settled_by(of), caps, wants, fed_lacks(town), full, filled, workers, on_owed(workers), day, self.unread)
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
        begun = None if (hit := self.settled.hit) and hit.told else hit
        while (done := self._to_a_finish(to, watched, seen)) is not None and seen is None and len(self.earlier) < GO_ON:
            if not unnoticed(self.over, begun, self.live.stands, self.economy, self.plan.catalogue, done):
                break
            self.earlier = (*self.earlier, done)
        return done

    def _to_a_finish(self, to: int, watched: frozenset[StateId] | None, seen: Callable[[Instant], None] | None) -> Finished | None:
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
            if not (known := self.settled.hit) or not known.still:
                if (there := self._due(at, watched)) is None:
                    if self.afresh or self.sets:
                        return None
                    continue
                if known:
                    known.still = there.town.economy == at.town.economy
                at = there
            finishes = finishes_at(at)
            done = min(finishes, default=None)
            if self.economy.time == to and not (done and done[0] == to):
                return None
            ends = self._moves(at, [to, *events(at), *(when for when, _ in finishes)], seen is None)
            if done and done[0] <= ends[-1]:
                there, card = replace(at.town, economy=self.economy), self.plan.catalogue.cards[done[1]]
                if nothing_over(self.plan.catalogue, card, self.economy.tallies):
                    self.economy = came_home_empty(there, card)
                    continue
                if stops_short(there, card):
                    self.economy = held_up(self.economy, card.id)
                    continue
                self.economy, told = finish(there, card)
                self.earlier += earlier(told, ends)
                return told

    def _due(self, at: Instant, watched: frozenset[StateId] | None) -> Instant | None:
        """All that happens before time moves, a kind at a time. None: something did, and the town is to be settled again, or the story asked
        first where `afresh` or `sets` says so."""
        taught = pins_down(replace(at.town, economy=lifted(replace(at.town, economy=fired(replace(at.town, economy=added(at.town)))))))
        if (paid := hurt_now(replace(at.town, economy=taught))) != self.economy:
            self.economy = paid
            return None
        for change in (returned, taken_over, let_go):
            self.economy, self.afresh = change(at.town)
            if self.afresh:
                return None
            at = replace(at, town=replace(at.town, economy=self.economy))
        for step in (way_taken, repaced):
            if (new := step(at.town)) != self.economy:
                self.economy = new
                return None
        economy, self.sets = withdrawn(at.town)
        if self.sets or economy != self.economy:
            self.economy = economy
            return None
        if (begun := begins(at.town)) != self.economy:
            self._left(begun)
            self.afresh = () if watched is None else left(self.economy, begun)
            self.economy = begun
            return None
        return at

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


def events(at: Instant) -> list[int]:
    """Every instant at which a rate or a count could change."""
    ends = full_at(at.town, at.table.each)
    return [*crossings(at), *coming(at.town.economy, at.town.plan.catalogue), *rising(at.town.economy), *(() if ends is None else (ends,))]
