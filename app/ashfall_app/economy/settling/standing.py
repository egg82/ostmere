"""One instant of a town: all that holds at it, and what counting it and writing it down come to. Each is worked out once for an economy by the
same facts, whichever loop comes by."""
from collections.abc import Callable, Mapping
from dataclasses import replace

from ...design.conditions import Value
from ...design.ids import StateId
from ..hands.claims import on_owed
from ..hands.heads import fed_lacks
from ..cardlife.piles import wanting
from ..limits.held import how_held
from ..limits.pelts import combed
from ..limits.rooms import room_now, running_now
from ..measures import Seen, counts
from ..state import Economy
from ..stores import Town, cap, open_backings
from .day import Days
from .instant import Instant, noted
from .once import answers, once
from .tables import settled_by


def instant_of(town: Town, unread: frozenset[StateId]) -> Instant:
    """Over this very town: another that asked may be another loop's, whose facts go on from here."""
    at = _instant(town)
    if at.town is town and not unread:
        return at
    assert isinstance(at.day, Days)
    return replace(at, town=town, day=at.day.over(town), unread=unread)


@once
def _instant(town: Town) -> Instant:
    workers = town.workers(town)
    running, wants = running_now(town, workers), wanting(town)
    behind = {b.reserve for b in open_backings(town)}
    stores = {s for u in running for s, _ in (*u.takes, *u.makes)} | town.economy.stores.keys() | {s for _, s in wants} | behind
    caps = {s: cap(town, s) for s in sorted(stores)}
    held = how_held(town, wants, caps, running, workers)
    full = frozenset(s for s, how in held.items() if how.full and not how.wanted_by)
    filled = frozenset(s for u in running for s, _ in u.makes)
    of = running, workers, held, room_now(town, workers)
    return Instant(town, settled_by(of), caps, wants, fed_lacks(town), full, filled, workers, on_owed(workers), Days(town, of, settled_by))


def counted(at: Instant) -> Mapping[StateId, Value]:
    """Every count but the levels that nobody reads."""
    every = _kept(at, "counted", lambda: counts(Seen(at.town, at.table, at.full, at.workers, at.day)))
    return {state: value for state, value in every.items() if state not in at.unread} if at.unread else every


def written(at: Instant) -> Economy:
    """What is written down of it, by the facts as they stand now. The same economy where nothing is new."""
    def work() -> Economy:
        new = combed(replace(at.town, economy=noted(at)))
        return at.town.economy if new == at.town.economy else new
    return _kept(at, "written", work)


def _kept[T](at: Instant, name: str, work: Callable[[], T]) -> T:
    """A count changes the facts under the instant that it was made from: what is read then is that instant's alone."""
    if at.town.facts.stands is not at.town.made_at:
        return work()
    known = answers(at.town)
    if name not in known:
        known[name] = work()
    return known[name]
