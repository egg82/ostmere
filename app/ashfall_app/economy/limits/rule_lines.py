"""The two amounts at which a rule on a store turns. A share is of the store's cap at that instant."""
from collections.abc import Iterable
from fractions import Fraction

from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..hands.days import waits_of
from ..needs.rules_over import over_by
from ..settling.free import free, freed_at
from ..settling.spans import moved, reaches
from ..shares import NONE, Table
from ..state import AmountMark, Mark, OnStore, Rule, ShareMark, StoreShare, TapRule
from ..stores import Town, amount_in, cap
from . import cellar

type Lines = tuple[int, int]
"""What the store must be past for the rule to come on, and to stay on. Engine units."""

type Line = tuple[int, Fraction]
"""A line, and how fast it moves as the cap does. Of two at one place, min and max take the one that is further that way a moment on."""


def lines(town: Town, rule: Rule, when: OnStore) -> Lines:
    on, until = moving_lines(rule, when, cap(town, when.store), NONE)
    return on[0], until[0]


def moving_lines(rule: Rule, when: OnStore, room: int, falls: Fraction) -> tuple[Line, Line]:
    """A rule that taps comes on at its mark, and one with a mix past it. Nothing is past full, so there a mark is reached as the store is full.
    It lets go at `until`, or a whole thing past the mark it comes on at where `until` is nearer than that or on the wrong side:
    any nearer, and it would turn on and off every second. Never under empty or past full. Where full or empty leaves no room for that
    thing, it comes on that much sooner instead. In a store with room for less than one, an "under" comes on as it is empty."""
    at_it = (-1 if when.over else 1) * isinstance(rule, TapRule)

    def value(mark: Mark) -> Line:
        return (mark.share_bp * room // 10_000, -falls * mark.share_bp / 10_000) if isinstance(mark, ShareMark) else min((mark.units, NONE), (room, -falls))

    def line(there: Line, off: int) -> Line:
        return min((there[0] + off, there[1]), (room - 1, -falls)) if when.over else (there[0] + off, there[1])

    at, until = value(when.at), value(when.until)
    if when.over:
        at = min(max(at, (QUANTITY_SCALE, NONE)), (room, -falls))
        until = max(min(until, (at[0] - QUANTITY_SCALE, at[1])), (0, NONE))
    else:
        at = min(at, max((room - QUANTITY_SCALE, -falls), (1, NONE)))
        until = min(max(until, (at[0] + QUANTITY_SCALE, at[1])), (room, -falls))
    return line(at, at_it), line(until, 0)


def full(town: Town, store: StoreId) -> bool:
    """A rule that fills it lets go here, whatever Next holds of it."""
    return amount_in(town.economy, store) >= max(cap(town, store), 1)


def bend_rooms(when: OnStore) -> set[int]:
    """The rooms at which a line of `moving_lines` starts to move another way."""
    marks = (when.at, when.until)
    amounts = {mark.units + by for mark in marks if isinstance(mark, AmountMark) for by in (-QUANTITY_SCALE, 0, QUANTITY_SCALE)}
    shares = [mark.share_bp for mark in marks if isinstance(mark, ShareMark)]
    parts = [*shares, *(10_000 - bp for bp in shares), *([abs(shares[0] - shares[1])] if len(shares) == 2 else [])]
    return {QUANTITY_SCALE} | amounts | {x * 10_000 // bp for x in amounts for bp in shares if bp} | {QUANTITY_SCALE * 10_000 // part for part in parts if part}


def rules_on_stores(town: Town) -> list[tuple[Rule, OnStore]]:
    """Of every rule that isn't over."""
    return [(rule, when) for day in town.economy.days.values() for rule in day.rules for when in waits_of(rule)
            if isinstance(when, OnStore) and over_by(town, rule) is None]


def turns(town: Town) -> list[tuple[StoreId, int]]:
    """What a store crosses as a rule comes on or lets go, as measures.Turn. A rule that fills one lets go at full at the latest."""
    out = list[tuple[StoreId, int]]()
    for rule, when in rules_on_stores(town):
        for line in lines(town, rule, when):
            at = freed_at(town, when.store, line + when.over)
            out.append((when.store, at if when.over else min(at, cap(town, when.store))))
    return out


def moving_turns(town: Town, table: Table, queued: StoreShare | None) -> Iterable[int | None]:
    """The seconds at which a store crosses a share of a cap that is itself on the move, as one of two in a cellar is. The queue's
    share is in whole things, so between its steps down it is a still amount: the second of the next one is given."""
    if queued and (falls := cellar.cap_falls(town, table, queued.store)) > 0:
        yield _step_down(town, queued, falls)
    for rule, when in rules_on_stores(town):
        if falls := cellar.cap_falls(town, table, when.store):
            yield from cellar.cap_turns(town, table, when.store)
            now, room = town.economy.time, cap(town, when.store)
            kinks = [at for kink in bend_rooms(when) if (at := reaches(falls, now, room - kink)) is not None and at > now]
            yield from kinks
            for which in (0, 1):
                yield _crosses(town, table, (rule, when), falls, which, min(kinks, default=None))


def _crosses(town: Town, table: Table, ruled: tuple[Rule, OnStore], falls: Fraction, which: int, kink: int | None) -> int | None:
    """The amount and the cap are each rounded by themselves, so the sum's own second is a few units off. Past the next kink the
    lines go another way, and that second is a stop of its own."""
    (rule, when), now = ruled, town.economy.time
    rate, there, room = table.rates.get(when.store, NONE), amount_in(town.economy, when.store), cap(town, when.store)

    def past(at: int) -> int:
        """How far the store is over the line, below 0 for under it."""
        return free(town, when.store, there + moved(rate, now, at)) - moving_lines(rule, when, room - moved(falls, now, at), falls)[which][0] - when.over

    closing, over = rate - moving_lines(rule, when, room, falls)[which][1], past(now) >= 0
    way = -1 if over else 1
    if closing * way <= 0:
        return None
    at = max(now, (reaches(closing, now, -past(now) - 4 * way) or now) - 1)
    if kink is not None and at > kink:
        return None
    while (past(at) >= 0) == over:
        if at == kink:
            return None
        at += 1
    return at


def _step_down(town: Town, queued: StoreShare, falls: Fraction) -> int | None:
    """When a falling cap makes the share one whole thing fewer."""
    room = cap(town, queued.store)
    things = -(-queued.share_bp * (room // QUANTITY_SCALE) // 10_000)
    under = ((things - 1) * 10_000 // queued.share_bp + 1) * QUANTITY_SCALE
    return reaches(falls, town.economy.time, room - under + 1)
