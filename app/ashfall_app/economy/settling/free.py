"""What is free of a store (SC23, SC81). Every entry of Next holds what it takes, in the list's order, and a rule counts only the rest.
Only the list holds stores: the player's tap, a job under way, the mix, the fire and meals take what they need as ever."""
from collections.abc import Mapping, Sequence, Set
from dataclasses import replace

from ...design.cards import Card
from ...engine.core.ids import CardId, StoreId
from ..hands.days import begun, in_next
from ..limits.floors import floor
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


def takes(town: Town, entry: Queued, piles: Set[StoreId] | None = None) -> Mapping[StoreId, int]:
    """What the stores must still hold for its next round, where stores are all it waits for. Nothing for a mix or an answer's hours. With one under way, what
    the one after it takes, if there is one in Next: that one has paid. For `piles` see `has_room`."""
    from ..cards import state_of  # deferred, as in `lacks`
    from ..hands.line_runs import has_begun, needs_of, price_of
    from ..loads.laying import price
    if isinstance(entry, QueuedMix | QueuedHours):
        return {}
    more = in_next(town.economy.orders.queue, entry.card) > 1
    card = town.plan.catalogue.cards[entry.card]
    if by_load(card):
        on = begun(town.economy.orders.queue, card.id) is not None
        return {} if on and not more or waits_for_more(town, entry, piles) else price(card)
    if isinstance(entry, QueuedRun):
        if waits_for_more(town, entry, piles):
            return {}
        if not has_begun(town, entry.card):
            return price_of(town, entry.card)
        return (needs_of(town, QueuedRun(entry.card)) or {}) if more else {}
    if under_way(state_of(town.economy, card.id)):
        if not (more and _ends_its_stage(town, card)):
            return {}
        town = _stage_done(town, card.id)
    return {} if waits_for_more(town, entry, piles) else lacks(town, card)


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


def waits_for_more(town: Town, entry: QueuedTap | QueuedRun, piles: Set[StoreId] | None = None) -> bool:
    """A season, a person, a level, a flag or no room for what it makes keeps it from starting, whatever is in the stores."""
    from ..cards import WAITS, Wait, is_open  # deferred, as in `lacks`
    from ..hands.heads import HANDS, keeps_from_next
    from ..hands.line_runs import held_line
    from ..limits.rooms import has_room
    from ..loads.laying import stands
    from ..placing.party_waits import waits_for_press
    card = town.plan.catalogue.cards[entry.card]
    if keeps_from_next(town, card) and not by_load(card) or card.standing is not None and not has_room(town, card, piles):
        return True
    if isinstance(entry, QueuedRun):
        return held_line(town, card.id)
    if by_load(card):
        return not stands(town, card)
    if waits_for_press(town, card):
        return False
    return not is_open(town, card) or any(holds(town, card) for why, holds in WAITS if why not in HANDS and why is not Wait.PILE)


@once
def _asked(town: Town, entries: Sequence[Queued]) -> list[Holds]:
    """A job that stands in the list twice asks once."""
    first = {entry.card: entry for entry in reversed(entries) if isinstance(entry, QueuedTap | QueuedRun)}
    return [(card, store, n) for card, entry in reversed(first.items()) for store, n in takes(town, entry).items()]


def not_held(there: int, n: int, least: int) -> int:
    """What an entry that asks for `n` leaves of `there` to those under it. It holds nothing of the `least` kept from it, which one under it may take."""
    return there - min(n, max(0, there - least))


def _with_held(level: int, n: int, least: int) -> int:
    """What must be there for `not_held` to leave `level`."""
    return level if level <= least else level + n


def _least(town: Town, card: CardId, store: StoreId) -> int:
    return floor(town, store, town.plan.catalogue.cards[card])


def start_turns(town: Town) -> list[tuple[StoreId, int]]:
    """What each store crosses as an entry can start, or no longer can, with what stands above it held, as measures.Turn."""
    asked = _asked(town, town.economy.orders.queue)
    return [(store, _before(town, asked[:i], store, n + _least(town, card, store))) for i, (card, store, n) in enumerate(asked)]


def _before(town: Town, above: Sequence[Holds], store: StoreId, level: int) -> int:
    """The amount in the store at which those `above` leave `level` of it."""
    for card, of, n in reversed(above):
        if of == store:
            level = _with_held(level, n, _least(town, card, store))
    return level


def kept_from(town: Town, entry: Queued) -> tuple[tuple[StoreId, CardId], ...]:
    """Each store that has too little for it and for all above it, with the first job above that holds some of it."""
    if isinstance(entry, QueuedMix | QueuedHours):
        return ()
    queue = town.economy.orders.queue
    above = _asked(town, queue[:queue.index(entry)] if entry in queue else queue)
    out: list[tuple[StoreId, CardId]] = []
    for store, n in takes(town, entry).items():
        holders = [hold for hold in above if hold[1] == store and hold[0] != entry.card]
        if holders and _before(town, holders, store, n + _least(town, entry.card, store)) > amount_in(town.economy, store):
            out.append((store, holders[0][0]))
    return tuple(out)


def held(town: Town) -> list[Holds]:
    """What each entry holds of what is there, in the list's order and each up to what it takes."""
    out, left = list[Holds](), dict[StoreId, int]()
    for card, store, n in _asked(town, town.economy.orders.queue):
        there = left.get(store, amount_in(town.economy, store))
        left[store] = not_held(there, n, _least(town, card, store))
        if some := there - left[store]:
            out.append((card, store, some))
    return out


def free(town: Town, store: StoreId, there: int | None = None) -> int:
    """What of the store, or of `there` in it, no entry holds."""
    there = amount_in(town.economy, store) if there is None else there
    for card, of, n in _asked(town, town.economy.orders.queue):
        if of == store:
            there = not_held(there, n, _least(town, card, store))
    return there


def freed_at(town: Town, store: StoreId, level: int) -> int:
    """The amount in the store at which what is free of it comes to `level`."""
    return _before(town, _asked(town, town.economy.orders.queue), store, level)
