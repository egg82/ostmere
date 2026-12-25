"""Bars that end and begin again while nothing else changes, for the loop to take in one step. A bar is the pattern only once the town has
been seen to go through it whole: what it is as the next begins must be, to the last field, what the rates alone make of it."""
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ...design.cards import Again
from ...design.conditions import Value
from ...design.ids import PLAYER, StateId
from ...engine.core.ids import CardId
from ...engine.core.segments import Segment
from ..cards import paces, state_of
from ..hands.line_runs import bar_now, needs_of, rate_of, rest_of, whole
from ..hands.times import WORKED
from ..limits.floors import floor
from ..limits.rooms import room_turns
from ..plan import Plan
from ..settling.instant import Instant
from ..settling.spans import reaches
from ..shares import NONE, Line, Table
from ..state import Day, Economy, Finished, QueuedRun, QueuedTap, TapRule
from ..stores import Town, amount_in


@dataclass(frozen=True)
class Bar:
    """One that has just begun, and that could come round again and again."""

    card: CardId
    line: bool
    """A rule runs it, and it finishes nothing that the story hears of."""
    pace: Fraction
    whole: int
    ends: int


@dataclass(frozen=True)
class Seen:
    """A bar that no event came between, and the town as the next begins if it changes nothing but its own count and what the rates move."""

    bar: Bar
    table: Table
    counts: Mapping[StateId, Value]
    then: Economy

    def again(self, bar: Bar, at: Instant, counts: Mapping[StateId, Value]) -> bool:
        return self.bar.card == bar.card and self.then == at.town.economy and self.table == at.table and self.counts == counts

    def moving(self, at: Instant) -> Instant:
        """An instant between two bars, as the rates of the bars move its stores: what it turns at is met by them."""
        still = tuple(replace(line, gets=NONE) for line in at.table.lines)
        moves = tuple(Line(CardId(f"moves:{store}"), store, NONE, rate) for store, rate in self.table.rates.items())
        return replace(at, table=replace(at.table, lines=(*still, *moves)), caps={**dict.fromkeys(self.table.rates, 0), **at.caps})


def begun(at: Instant) -> Bar | None:
    """The one that begins at this instant, if one does."""
    town, now, run = at.town, at.town.economy.time, bar_now(at.town.economy)
    if at.table.piles:
        return None
    if run is not None:
        pace, size = rate_of(town, at.table.each, run.card), whole(town.plan.catalogue.cards[run.card], town.facts)
        return None if run.done or (ends := reaches(pace, now, size)) is None else Bar(run.card, True, pace, size, ends)
    if not (cards := [card for card in town.economy.cards if _comes_round(town.plan, town.economy, card)]):
        return None
    all_paces = paces(town, at.table.hands)
    bars = [Bar(card, False, *all_paces[card], ends) for card in cards
            if card in all_paces and (ends := reaches(all_paces[card][0], now, all_paces[card][1])) is not None]
    return min(bars, key=lambda bar: (bar.ends, bar.card), default=None)


def _comes_round(plan: Plan, economy: Economy, ident: CardId) -> bool:
    """It has just begun, moves nothing as it begins or finishes, and its count is past every number that something in the sheets has for it."""
    card, state = plan.catalogue.cards[ident], economy.cards[ident]
    if state.work != Segment(economy.time, 0, 0) or state.ends is not None or state.trip or state.chances or state.paid or state.held:
        return False
    if card.stages is not None or card.again is not Again.TAP or card.pays or card.brings or card.marks or card.outcomes or card.practice_hh or card.needs:
        return False
    most = plan.numbered.get(ident, 0)
    return ident not in plan.with_card and most is not None and state.stage > most


def next_begun(bar: Bar, town: Economy) -> Economy:
    """`town` as the bar is full, with the next one in its place."""
    if bar.line:
        day = town.days[PLAYER]
        return replace(town, days={**town.days, PLAYER: replace(day, bars={**day.bars, bar.card: 0})})
    state = town.cards[bar.card]
    return replace(town, cards={**town.cards, bar.card: replace(state, stage=state.stage + 1, work=Segment(town.time, 0, 0))})


def asked(at: Instant) -> Iterator[int]:
    """When a store comes to hold what a card or a line needs to begin, or no longer does, or to have room for it, and when a hurt is over. The loop doesn't stop
    for all of these: as a bar ends is when they are read."""
    town, economy = at.town, at.town.economy
    marks = [(store, left) for (_, store), left in at.wants.items()]
    marks += [need for card in _lines(town) for need in (needs_of(town, rest_of(economy, card)) or {}).items()]
    marks += [(store, mark - floor(town, store)) for card in _lines(town) for store, mark in room_turns(town, town.plan.catalogue.cards[card])]
    for store, needs in marks:
        rate, more = at.table.rates.get(store, NONE), needs + floor(town, store) - amount_in(economy, store)
        if (when := reaches(rate, economy.time, more if rate > 0 else more - 1)) is not None:
            yield when
    yield from (when for hurt in economy.hurts for when in (hurt.bed_until, hurt.work_until) if when > economy.time)


def _lines(town: Town) -> set[CardId]:
    """Those that a rule or an entry of the queue may run, and those with a bar."""
    day = town.economy.days.get(PLAYER, Day(None))
    ruled = {rule.card for rule in day.rules if isinstance(rule, TapRule) and town.plan.catalogue.cards[rule.card].standing}
    return ruled | {entry.card for entry in town.economy.orders.queue if isinstance(entry, QueuedRun)} | day.bars.keys()


def ends_before(bar: Bar, economy: Economy, event: int) -> list[int]:
    """When this bar and those after it end, before `event`, and no more of them than an entry of the queue asks for."""
    out, stage = list[int](), state_of(economy, bar.card).stage
    most = min((entry.until - stage for entry in economy.orders.queue if isinstance(entry, QueuedTap) and entry.card == bar.card and entry.until > stage),
               default=None)
    ends: int | None = bar.ends
    while ends is not None and ends < event and (most is None or len(out) < most):
        out.append(ends)
        ends = reaches(bar.pace, ends, bar.whole)
    return out


def with_bars(bar: Bar, town: Economy, more: int) -> Economy:
    """`town` as one bar is full, with so many more before it."""
    if bar.line:
        name = WORKED + bar.card
        return replace(town, tallies={**town.tallies, name: town.tallies[name] + more * bar.whole})
    state = town.cards[bar.card]
    return replace(town, cards={**town.cards, bar.card: replace(state, stage=state.stage + more)})


def earlier(last: Finished, ends: list[int]) -> tuple[Finished, ...]:
    """The finishes before the last of these, which are as it is but for when and for their count."""
    return tuple(replace(last, stage=last.stage - len(ends) + n, at=at) for n, at in enumerate(ends[:-1], 1))
