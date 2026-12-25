"""A line of the mix that is run once, by an entry of the queue or by a rule. The line has the hands as a tapped card has them, by
`Day.tap`, and the entry counts what they do, or `Day.bars` for a rule, since a line keeps no count of its own."""
import math
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.cards import Card
from ...design.conditions import Facts
from ...design.evaluate import first
from ...design.ids import PLAYER, PersonId
from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import RATE_SCALE
from ..limits.floors import spare
from ..limits.rooms import has_room, room_turns
from ..settling.spans import moved, reaches
from ..shares import NONE
from ..skills.tops import faster
from ..state import Day, Economy, OnStore, Queued, QueuedRun, TapRule
from ..stores import Town, amount_in, line_use

HOUR = 3600
type Each = Mapping[PersonId, Mapping[CardId, Fraction]]


def whole(card: Card, facts: Facts) -> int:
    """Thousandths of a hand-second in its bar, at the pace the card's skill makes of an hour, as every other bar is worked."""
    return int((first(card.work_hh, facts.holds) or NONE) * HOUR) * RATE_SCALE


def left(town: Town, entry: QueuedRun) -> int:
    return max(0, whole(town.plan.catalogue.cards[entry.card], town.facts) - entry.done)


def running(economy: Economy) -> tuple[int, QueuedRun] | None:
    """The entry the hands are on, and its place: the first of the line that has them."""
    day = economy.days.get(PLAYER)
    if day and day.tap in day.bars:
        return None
    return next(((n, entry) for n, entry in enumerate(economy.orders.queue) if day and isinstance(entry, QueuedRun) and entry.card == day.tap), None)


def bar_now(economy: Economy) -> QueuedRun | None:
    """The run the hands are on that no entry of the queue counts."""
    day = economy.days.get(PLAYER)
    return QueuedRun(day.tap, day.bars[day.tap]) if day and day.tap is not None and day.tap in day.bars else None


def has_hands(economy: Economy, card: CardId) -> bool:
    return economy.days.get(PLAYER, Day(None)).tap == card


def _run_now(economy: Economy) -> QueuedRun | None:
    now = running(economy)
    return now[1] if now else bar_now(economy)


def tapped(economy: Economy, card: CardId) -> Economy:
    """The line has the hands, and goes on from what is done of its bar. The first entry of the queue that runs it counts, if one does."""
    day = economy.days.get(PLAYER, Day(None))
    n = next((n for n, entry in enumerate(economy.orders.queue) if isinstance(entry, QueuedRun) and entry.card == card), None)
    if n is None:
        return replace(economy, days={**economy.days, PLAYER: replace(day, tap=card, bars={card: 0, **day.bars})})
    queue = tuple(replace(entry, done=entry.done + day.bars.get(card, 0)) if at == n and isinstance(entry, QueuedRun) else entry
                  for at, entry in enumerate(economy.orders.queue))
    return replace(barless(economy, card, tap=card), orders=replace(economy.orders, queue=queue))


def barless(economy: Economy, card: CardId, tap: CardId | None = None) -> Economy:
    """Nothing is kept of the line's bar, and `tap` has the hands."""
    day = economy.days.get(PLAYER, Day(None))
    return replace(economy, days={**economy.days, PLAYER: replace(day, tap=tap, bars={c: n for c, n in day.bars.items() if c != card})})


def _pace(town: Town, card: Card) -> Fraction:
    return faster(card, town.facts, town.economy.skills, town.plan.catalogue.effects)


def rate_of(town: Town, each: Each, card: CardId) -> Fraction:
    return each.get(PLAYER, {}).get(card, NONE) * _pace(town, town.plan.catalogue.cards[card])


def put_in(town: Town, each: Each, card: CardId, to: int) -> int:
    """What the player's hands do of the line from the economy's own time to `to`. A run does no more than is left of its bar."""
    now, more = _run_now(town.economy), moved(rate_of(town, each, card), town.economy.time, to)
    return min(left(town, now), more) if now and now.card == card else more


def counted(town: Town, each: Each, to: int) -> Economy:
    """With what these hands do of the run they are on from the economy's own time to `to`, and nothing else moved."""
    economy, queue = town.economy, town.economy.orders.queue
    if (entry := _run_now(economy)) is None:
        return economy
    done = entry.done + put_in(town, each, entry.card, to)
    if (now := running(economy)) is None:
        day = economy.days[PLAYER]
        return replace(economy, days={**economy.days, PLAYER: replace(day, bars={**day.bars, entry.card: done})})
    return replace(economy, orders=replace(economy.orders, queue=(*queue[:now[0]], replace(entry, done=done), *queue[now[0] + 1:])))


def full_at(town: Town, each: Each) -> int | None:
    now = _run_now(town.economy)
    return None if now is None else reaches(rate_of(town, each, now.card), town.economy.time, left(town, now))


def needs_of(town: Town, entry: QueuedRun) -> Mapping[StoreId, int] | None:
    """What the rest of it takes, in engine units. None while the line is closed."""
    card = town.plan.catalogue.cards[entry.card]
    use = line_use(town, card, True)
    return None if use is None else {store: math.ceil(n / _pace(town, card) * left(town, entry)) for store, n in use.takes}


def makes_of(town: Town, entry: QueuedRun) -> Mapping[StoreId, int]:
    """What the rest of it makes, in engine units, whether or not there is room. Nothing while the line is closed."""
    card = town.plan.catalogue.cards[entry.card]
    use = line_use(town, card, True)
    return {} if use is None else {store: int(n / _pace(town, card) * left(town, entry)) for store, n in use.makes}


def _open(town: Town, entry: QueuedRun) -> bool:
    """The line can be worked, nothing it takes has run out and waits to fill, and it wouldn't only waste that."""
    needs = needs_of(town, entry)
    return needs is not None and not any(pause.store in needs for pause in town.economy.pauses) and has_room(town, town.plan.catalogue.cards[entry.card])


def rest_of(economy: Economy, card: CardId) -> QueuedRun:
    """The line's bar as `tapped` would take it up."""
    bars = economy.days.get(PLAYER, Day(None)).bars
    entry = next((entry for entry in economy.orders.queue if isinstance(entry, QueuedRun) and entry.card == card), QueuedRun(card))
    return replace(entry, done=entry.done + bars.get(card, 0))


def price_of(town: Town, card: CardId) -> Mapping[StoreId, int]:
    """What the rest of its bar takes, which the stores must hold for it to begin."""
    return needs_of(town, rest_of(town.economy, card)) or {}


def can_begin(town: Town, card: CardId) -> bool:
    """The stores hold all that the rest of the bar takes, as they must for a card's price, and one that it makes has room."""
    return _open(town, rest_of(town.economy, card)) and all(spare(town, store) >= n for store, n in price_of(town, card).items())


def begin_turns(town: Town) -> list[tuple[StoreId, int]]:
    """What each store crosses as an entry can begin, or the line of a rule that is on or goes by no store, as measures.Turn. The line that
    has the hands has begun: what its rest takes falls with the store, so its mark would be crossed each second."""
    day = town.economy.days.get(PLAYER, Day(None))
    ruled = [rule.card for n, rule in enumerate(day.rules) if isinstance(rule, TapRule) and (n in day.on or not isinstance(rule.when, OnStore))]
    lines = [card for card in ruled if town.plan.catalogue.cards[card].standing]
    lines += [entry.card for entry in town.economy.orders.queue if isinstance(entry, QueuedRun)]
    waiting = [card for card in dict.fromkeys(lines) if card != day.tap]
    return [*((store, n + amount_in(town.economy, store) - spare(town, store)) for card in waiting
              for store, n in price_of(town, card).items()),
            *(turn for card in waiting for turn in room_turns(town, town.plan.catalogue.cards[card]))]


def let_go(town: Town) -> Economy:
    """The hands leave a line that has run out of what it takes, has no room for what it makes, or is closed. Its count is kept."""
    now = _run_now(town.economy)
    return town.economy if now is None or _open(town, now) else untapped(town.economy)


def untapped(economy: Economy) -> Economy:
    return replace(economy, days={**economy.days, PLAYER: replace(economy.days[PLAYER], tap=None)})


def sent_again(was: tuple[Queued, ...], queue: tuple[Queued, ...]) -> tuple[Queued, ...]:
    """The player's new list, in which each run has the count that the same one of its line had in the old."""
    counts = dict[CardId, list[int]]()
    for entry in was:
        if isinstance(entry, QueuedRun):
            counts.setdefault(entry.card, []).append(entry.done)
    return tuple(replace(entry, done=counts[entry.card].pop(0) if counts.get(entry.card) else 0) if isinstance(entry, QueuedRun) else entry
                 for entry in queue)
