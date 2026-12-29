"""What is free of a store (SC23, SC81). Every entry of Next holds what it takes, in the list's order, and a rule counts only the rest.
Only the list holds stores: the player's tap, a job under way, the mix, the fire and meals take what they need as ever."""
from collections.abc import Mapping, Sequence
from dataclasses import replace

from ...design.cards import Card
from ...engine.core.ids import CardId, StoreId
from ..hands.days import begun, in_next
from ..limits.floors import floor, spare
from ..loads.lying import by_load
from ..stages import under_way
from ..state import Queued, QueuedHours, QueuedMix, QueuedRun, QueuedTap
from ..stores import Town, amount_in
from .once import once

type Holds = tuple[CardId, StoreId, int]
"""The entry's job, and how much of the store it holds. Engine units."""


def lacks(town: Town, card: Card) -> dict[StoreId, int]:
    """What its next stage asks that isn't in its pile."""
    from ..cards import asks, goes_now, state_of  # deferred: cards -> changes -> ... -> mixes -> rule_lines -> here
    state = state_of(town.economy, card.id)
    return {store: left for store, n in asks(town, card, goes_now(town, card)).items() if (left := n - state.pile.get(store, 0)) > 0}


def takes(town: Town, entry: Queued) -> Mapping[StoreId, int]:
    """What the stores must still hold for its next round, where stores are all it waits for. Nothing for a mix or an answer's hours. With one under way, what
    the one after it takes, if there is one in Next: that one has paid."""
    from ..cards import state_of  # deferred, as in `lacks`
    from ..hands.line_runs import has_begun, needs_of, price_of
    from ..loads.laying import price
    if isinstance(entry, QueuedMix | QueuedHours):
        return {}
    more = in_next(town.economy.orders.queue, entry.card) > 1
    card = town.plan.catalogue.cards[entry.card]
    if by_load(card):
        on = begun(town.economy.orders.queue, card.id) is not None
        return {} if on and not more or waits_for_more(town, entry) else price(card)
    if isinstance(entry, QueuedRun):
        if waits_for_more(town, entry):
            return {}
        if not has_begun(town, entry.card):
            return price_of(town, entry.card)
        return (needs_of(town, QueuedRun(entry.card)) or {}) if more else {}
    if under_way(state_of(town.economy, card.id)):
        if not (more and _ends_its_stage(town, card)):
            return {}
        town = _stage_done(town, card.id)
    return {} if waits_for_more(town, entry) else lacks(town, card)


def next_price(town: Town, entry: QueuedTap | QueuedRun) -> Mapping[StoreId, int]:
    """What the next round or load of a line's entry takes. Its room isn't asked: that asks which job gathers, which asks this."""
    from ..hands.line_runs import has_begun, held_line, price_of  # deferred, as in `takes`
    from ..loads.laying import price
    card = town.plan.catalogue.cards[entry.card]
    if isinstance(entry, QueuedTap):
        return {} if entry.began is not None and entry.times == 1 else price(card)
    return {} if has_begun(town, card.id) and entry.times == 1 or held_line(town, card.id) else price_of(town, card.id)


def _ends_its_stage(town: Town, card: Card) -> bool:
    """The step under way, or the one a tap would go on with, is the stage's last: a stage is paid for once (SC23)."""
    from ..cards import work_of  # deferred, as in `lacks`
    from .notch import ends, next_notch
    end = ends(town.economy, card.id) or next_notch(town, card)
    return end is None or end >= work_of(town, card)


def _stage_done(town: Town, card: CardId) -> Town:
    from ..cards import state_of  # deferred, as in `lacks`
    state = state_of(town.economy, card)
    done = replace(state, stage=state.stage + 1, work=None, pile={})
    return replace(town, economy=replace(town.economy, cards={**town.economy.cards, card: done}))


def waits_for_more(town: Town, entry: QueuedTap | QueuedRun) -> bool:
    """A season, a person, a level, a flag or no room for what it makes keeps it from starting, whatever is in the stores."""
    from ..cards import WAITS, Wait, is_open  # deferred, as in `lacks`
    from ..hands.heads import HANDS, away
    from ..hands.line_runs import held_line
    from ..limits.rooms import has_room
    from ..loads.laying import stands
    card = town.plan.catalogue.cards[entry.card]
    if away(town, card) and not by_load(card) or card.standing is not None and not has_room(town, card):
        return True
    if isinstance(entry, QueuedRun):
        return held_line(town, card.id)
    if by_load(card):
        return not stands(town, card)
    return not is_open(town, card) or any(holds(town, card) for why, holds in WAITS if why not in HANDS and why is not Wait.PILE)


@once
def _asked(town: Town, entries: Sequence[Queued]) -> list[Holds]:
    """A job that stands in the list twice asks once."""
    first = {entry.card: entry for entry in reversed(entries) if isinstance(entry, QueuedTap | QueuedRun)}
    return [(card, store, n) for card, entry in reversed(first.items()) for store, n in takes(town, entry).items()]


def start_turns(town: Town) -> list[tuple[StoreId, int]]:
    """What each store crosses as an entry can start, or no longer can, with what stands above it held, as measures.Turn."""
    out, above = list[tuple[StoreId, int]](), dict[StoreId, int]()
    for _, store, n in _asked(town, town.economy.orders.queue):
        above[store] = above.get(store, 0) + n
        out.append((store, above[store] + floor(town, store)))
    return out


def kept_from(town: Town, entry: Queued) -> tuple[tuple[StoreId, CardId], ...]:
    """Each store that has too little for it and for all above it, with the first job above that holds some of it."""
    if isinstance(entry, QueuedMix | QueuedHours):
        return ()
    queue = town.economy.orders.queue
    above = _asked(town, queue[:queue.index(entry)] if entry in queue else queue)
    out: list[tuple[StoreId, CardId]] = []
    for store, n in takes(town, entry).items():
        holders = [(card, held) for card, of, held in above if of == store and card != entry.card]
        if holders and sum(held for _, held in holders) + n > spare(town, store):
            out.append((store, holders[0][0]))
    return tuple(out)


def held(town: Town) -> list[Holds]:
    """What each entry holds of what is there, in the list's order and each up to what it takes."""
    out, left = list[Holds](), dict[StoreId, int]()
    for card, store, n in _asked(town, town.economy.orders.queue):
        there = left.setdefault(store, spare(town, store))
        if some := min(n, there):
            out.append((card, store, some))
            left[store] = there - some
    return out


def free(town: Town, store: StoreId, there: int | None = None) -> int:
    """What of the store, or of `there` in it, no entry holds."""
    there = amount_in(town.economy, store) if there is None else there
    asked = sum(n for _, of, n in _asked(town, town.economy.orders.queue) if of == store)
    return there - min(asked, max(0, there - floor(town, store)))


def freed_at(town: Town, store: StoreId, level: int) -> int:
    """The amount in the store at which what is free of it comes to `level`."""
    if level <= floor(town, store):
        return level
    return level + sum(n for _, of, n in _asked(town, town.economy.orders.queue) if of == store)
