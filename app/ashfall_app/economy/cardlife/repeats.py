"""Bars that end and begin again while nothing else changes, for the loop to take in one step. A bar is the pattern only once the town has
been seen to go through it whole: what it is as the next begins must be, to the last field, what the rates alone make of it."""
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ...design.conditions import Value
from ...design.ids import PLAYER, StateId
from ...engine.core.ids import CardId
from ..hands.line_runs import bar_now, needs_of, rate_of, rest_of, whole
from ..hands.times import WORKED
from ..limits.floors import floor
from ..settling.instant import Instant
from ..settling.spans import reaches
from ..shares import NONE, Line, Table
from ..state import Day, Economy, QueuedRun, TapRule
from ..stores import Town, amount_in


@dataclass(frozen=True)
class Bar:
    """One that has just begun, and that could come round again and again."""

    card: CardId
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
    town, run = at.town, bar_now(at.town.economy)
    if run is None or run.done or at.table.piles:
        return None
    pace, size = rate_of(town, at.table.each, run.card), whole(town.plan.catalogue.cards[run.card], town.facts)
    ends = reaches(pace, town.economy.time, size)
    return None if ends is None else Bar(run.card, pace, size, ends)


def next_begun(bar: Bar, town: Economy) -> Economy:
    """`town` as the bar is full, with the next one in its place."""
    day = town.days[PLAYER]
    return replace(town, days={**town.days, PLAYER: replace(day, bars={**day.bars, bar.card: 0})})


def asked(at: Instant) -> Iterator[int]:
    """When a store comes to hold what a card or a line needs to begin, or no longer does, and when a hurt is over. The loop doesn't stop
    for all of these: as a bar ends is when they are read."""
    town, economy = at.town, at.town.economy
    marks = [(store, left) for (_, store), left in at.wants.items()]
    marks += [need for card in _lines(town) for need in (needs_of(town, rest_of(economy, card)) or {}).items()]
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


def ends_before(bar: Bar, event: int) -> list[int]:
    """When this bar and those after it end, before `event`."""
    out = list[int]()
    ends: int | None = bar.ends
    while ends is not None and ends < event:
        out.append(ends)
        ends = reaches(bar.pace, ends, bar.whole)
    return out


def with_bars(bar: Bar, town: Economy, more: int) -> Economy:
    """`town` as one bar is full, with so many more before it."""
    name = WORKED + bar.card
    return replace(town, tallies={**town.tallies, name: town.tallies[name] + more * bar.whole})
