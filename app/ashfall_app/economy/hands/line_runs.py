"""An entry of the queue that runs a line of the mix once. The line has the hands as a tapped card has them, by `Day.tap`, and the
entry counts what they do, since a line keeps no count of its own."""
import math
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.cards import Card
from ...design.evaluate import first
from ...design.ids import PLAYER, PersonId
from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import RATE_SCALE
from ..limits.floors import spare
from ..settling.spans import moved, reaches
from ..shares import NONE
from ..skills.tops import faster
from ..state import Economy, Queued, QueuedRun
from ..stores import Town, amount_in, line_use

HOUR = 3600
type Each = Mapping[PersonId, Mapping[CardId, Fraction]]


def left(town: Town, entry: QueuedRun) -> int:
    """Thousandths of a hand-second, at the pace the card's skill makes of an hour, as every other bar is worked."""
    hours = first(town.plan.catalogue.cards[entry.card].work_hh, town.facts.holds) or NONE
    return max(0, int(hours * HOUR) * RATE_SCALE - entry.done)


def running(economy: Economy) -> tuple[int, QueuedRun] | None:
    """The entry the hands are on, and its place: the first of the line that has them."""
    day = economy.days.get(PLAYER)
    return next(((n, entry) for n, entry in enumerate(economy.orders.queue) if day and isinstance(entry, QueuedRun) and entry.card == day.tap), None)


def _pace(town: Town, card: Card) -> Fraction:
    return faster(card, town.facts, town.economy.skills, town.plan.catalogue.effects)


def _rate(town: Town, each: Each, entry: QueuedRun) -> Fraction:
    return each.get(PLAYER, {}).get(entry.card, NONE) * _pace(town, town.plan.catalogue.cards[entry.card])


def queue_at(town: Town, each: Each, to: int) -> tuple[Queued, ...]:
    """The queue at `to`, with these hands on the cards since the economy's own time."""
    queue = town.economy.orders.queue
    if (now := running(town.economy)) is None:
        return queue
    n, entry = now
    more = min(left(town, entry), moved(_rate(town, each, entry), town.economy.time, to))
    return (*queue[:n], replace(entry, done=entry.done + more), *queue[n + 1:])


def full_at(town: Town, each: Each) -> int | None:
    now = running(town.economy)
    return None if now is None else reaches(_rate(town, each, now[1]), town.economy.time, left(town, now[1]))


def needs_of(town: Town, entry: QueuedRun) -> Mapping[StoreId, int] | None:
    """What the rest of it takes, in engine units. None while the line is closed."""
    card = town.plan.catalogue.cards[entry.card]
    use = line_use(town, card, True)
    return None if use is None else {store: math.ceil(n / _pace(town, card) * left(town, entry)) for store, n in use.takes}


def _open(town: Town, entry: QueuedRun) -> bool:
    """The line can be worked, and nothing it takes has run out and waits to fill."""
    needs = needs_of(town, entry)
    return needs is not None and not any(pause.store in needs for pause in town.economy.pauses)


def can_begin(town: Town, entry: QueuedRun) -> bool:
    """The stores hold all that it takes, as they must for a card's price."""
    return _open(town, entry) and all(spare(town, store) >= n for store, n in (needs_of(town, entry) or {}).items())


def begin_turns(town: Town) -> list[tuple[StoreId, int]]:
    """What each store crosses as an entry can begin, as measures.Turn."""
    return [(store, n + amount_in(town.economy, store) - spare(town, store)) for entry in town.economy.orders.queue
            if isinstance(entry, QueuedRun) for store, n in (needs_of(town, entry) or {}).items()]


def let_go(town: Town) -> Economy:
    """The hands leave a line that has run out of what it takes, or is closed. The entry keeps its count."""
    now = running(town.economy)
    return town.economy if now is None or _open(town, now[1]) else untapped(town.economy)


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
