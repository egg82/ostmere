"""Raw meat and smoked strips over their own stores' room are in one cellar (`stores.cap`). While both are, one's rise is the
other's loss, so what is left is watched as one number."""
import math
from bisect import bisect_left
from collections.abc import Iterable, Mapping
from fractions import Fraction

from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..settling.spans import moved, reaches
from ..shares import NONE, Table
from ..stores import MEAT, STRIPS, Town, amount_in, cap, cellar_room, own_room

BOTH = (MEAT, STRIPS)


def left(town: Town) -> int | None:
    """What more the two can hold between them, below 0 for too much already. None while either is within its own store."""
    over = [amount_in(town.economy, store) - _own(town, store) for store in BOTH]
    return _room(town) - sum(over) if _room(town) and min(over) > 0 else None


def coupled(town: Town) -> frozenset[StoreId]:
    """Those over their own room in a cellar: the other's cap goes by how much more."""
    return frozenset(store for store in BOTH if _room(town) and amount_in(town.economy, store) > _own(town, store))


def own_turns(town: Town) -> Iterable[tuple[StoreId, int]]:
    """What each crosses as it comes to fill its own room, and goes past it, as measures.Turn."""
    return ((store, _own(town, store) + past) for store in BOTH if _room(town) for past in (0, 1))


def packed(town: Town, store: StoreId) -> bool:
    """Full, and still so until an hour's draw on the two has left it: they would else fill and stop each other each second."""
    return store in BOTH and store in town.economy.parted and left(town) is not None


def stays_packed(town: Town, table: Table, store: StoreId) -> bool | None:
    """None where the store's own cap says it."""
    if store not in BOTH or (more := left(town)) is None:
        return None
    return more <= 0 or store in town.economy.parted and more < _an_hour(town, table)


def turns(town: Town, table: Table) -> Iterable[int | None]:
    """When either passes its own store's room, and when what is left for both is gone, or is an hour's draw again."""
    if not _room(town):
        return
    rates, now = [table.rates.get(store, NONE) for store in BOTH], town.economy.time
    for store, rate in zip(BOTH, rates, strict=True):
        by = _own(town, store) - amount_in(town.economy, store)
        yield reaches(rate, now, by + (rate > 0))
    if (more := left(town)) is not None:
        yield _together(rates, now, more)
        if any(packed(town, store) for store in BOTH):
            yield _together(rates, now, more - _an_hour(town, table))


def cap_falls(town: Town, table: Table, store: StoreId) -> Fraction:
    """How fast the store's cap goes down as the other of the two fills the cellar. Below 0 as it empties."""
    if store not in BOTH or not _room(town):
        return NONE
    other = STRIPS if store == MEAT else MEAT
    rate, over = table.rates.get(other, NONE), amount_in(town.economy, other) - _own(town, other)
    inside = 0 <= over < _room(town) if rate > 0 else 0 < over <= _room(town)
    held = _own(town, store) + _room(town) - over
    asked = _asked(town, store)
    return rate if inside and (held > asked or held == asked and rate < 0) else NONE


def cap_at(town: Town, table: Table, store: StoreId, time: int) -> int:
    """The store's cap at `time`, if the other of the two goes on as it does now."""
    if store not in BOTH or not _room(town):
        return cap(town, store)
    other = STRIPS if store == MEAT else MEAT
    over = amount_in(town.economy, other) - _own(town, other) + moved(table.rates.get(other, NONE), town.economy.time, time)
    return max(_asked(town, store), _own(town, store) + max(0, _room(town) - max(0, over)))


def full_at(town: Town, table: Table, store: StoreId, rate: Fraction) -> int | None:
    """The first second at which the store, rising at `rate`, is at its cap, which goes as `cap_at` has it."""
    there, now = amount_in(town.economy, store), town.economy.time
    least = most = cap(town, store)
    if store in BOTH and _room(town):
        least, most = max(_asked(town, store), _own(town, store)), max(_asked(town, store), _own(town, store) + _room(town))
    if (end := reaches(rate, now, most - there)) is None:
        return None
    start = reaches(rate, now, least - there) or now   # before it no cap is reached, and past it the two meet once
    return start + bisect_left(range(start, end), True, key=lambda t: there + moved(rate, now, t) >= cap_at(town, table, store, t))


def cap_stands(town: Town, table: Table, store: StoreId, until: int) -> bool:
    """Whether the cap is at `until` what it is now: else a time that rests on it is false, and isn't told."""
    return cap_at(town, table, store, until) == cap_at(town, table, store, town.economy.time)


def cap_turns(town: Town, table: Table, store: StoreId) -> Iterable[int | None]:
    """When a cap that moves comes down to the largest cost asked of its store, and stays there."""
    other = STRIPS if store == MEAT else MEAT
    left_there = _own(town, other) + _own(town, store) + _room(town) - _asked(town, store) - amount_in(town.economy, other)
    yield reaches(table.rates.get(other, NONE), town.economy.time, left_there)


def _asked(town: Town, store: StoreId) -> int:
    return int(town.asked.get(store, NONE) * QUANTITY_SCALE)


def held_to(town: Town, was: Mapping[StoreId, int], now: dict[StoreId, int], caps: Mapping[StoreId, int]) -> None:
    """Each at most at its cap, or where it was if that is more. Of the two, one's cap moves with the other, so they are held to the
    cellar's room between them: what the last second brought past it comes off what rose."""
    shared = BOTH if _room(town) else ()
    for store in now:
        top = max(caps[store], _own(town, store) + _room(town)) if store in shared else caps[store]
        now[store] = max(0, min(now[store], max(was[store], top)))
    past = _over(town, now) - max(_room(town), _over(town, was)) if shared else 0
    for store in shared:
        less = max(0, min(past, now.get(store, 0) - was.get(store, 0)))
        if less:
            now[store] -= less
            past -= less


def _over(town: Town, held: Mapping[StoreId, int]) -> int:
    return sum(max(0, held.get(store, 0) - _own(town, store)) for store in BOTH)


def _own(town: Town, store: StoreId) -> int:
    return int(own_room(town, store) * QUANTITY_SCALE)


def _room(town: Town) -> int:
    return int(cellar_room(town, MEAT) * QUANTITY_SCALE)


def _an_hour(town: Town, table: Table) -> int:
    return min(_room(town), math.ceil(-sum((x.want for x in table.lines if x.store in BOTH and x.want < 0), NONE) * QUANTITY_SCALE))


def _together(rates: list[Fraction], since: int, by: int) -> int | None:
    """The first second at which the two have moved `by` between them. Each is rounded by itself, so the sum's own second is up to
    two units early."""
    whole, way = sum(rates, NONE), 1 if by > 0 else -1
    if by == 0 or whole * way <= 0:
        return None
    at = max(since, (reaches(whole, since, by - 2 * way) or since) - 1)
    while way * sum(moved(rate, since, at) for rate in rates) < way * by:
        at += 1
    return at
