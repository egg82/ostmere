"""The two amounts at which a rule on a store turns. A share is of the store's cap at that instant."""
from collections.abc import Iterable
from fractions import Fraction

from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..settling.spans import moved, reaches
from ..shares import NONE, Table
from ..state import OnStore, Rule, StoreShare, StoreShares, TapRule
from ..stores import Town, amount_in, cap
from . import cellar

type Lines = tuple[int, int]
"""What the store must be past for the rule to come on, and to stay on. Engine units."""


def lines(town: Town, rule: Rule, when: OnStore) -> Lines:
    return _of(rule, when, cap(town, when.store) if isinstance(when, StoreShares) else 0)


def _of(rule: Rule, when: OnStore, room: int) -> Lines:
    """A rule that taps comes on at its level, and one with a mix past it. Nothing is past full, so there a share is reached as the store is full."""
    at_it = (-1 if when.over else 1) * isinstance(rule, TapRule)
    if not isinstance(when, StoreShares):
        return when.level + at_it, when.until
    on, until = (when.share_bp * room // 10_000 + at_it, when.until_bp * room // 10_000)
    return (min(on, room - 1), min(until, room - 1)) if when.over else (on, until)


def rules_on_stores(town: Town) -> list[tuple[Rule, OnStore]]:
    return [(rule, rule.when) for day in town.economy.days.values() for rule in day.rules if isinstance(rule.when, OnStore)]


def turns(town: Town) -> list[tuple[StoreId, int]]:
    """What a store crosses as a rule comes on or lets go, as measures.Turn."""
    return [(when.store, line + when.over) for rule, when in rules_on_stores(town) for line in lines(town, rule, when)]


def moving_turns(town: Town, table: Table, queued: StoreShare | None) -> Iterable[int | None]:
    """The seconds at which a store crosses a share of a cap that is itself on the move, as one of two in a cellar is. The queue's
    share is in whole things, so between its steps down it is a still amount: the second of the next one is given."""
    if queued and (falls := cellar.cap_falls(town, table, queued.store)) > 0:
        yield _step_down(town, queued, falls)
    for rule, when in rules_on_stores(town):
        if isinstance(when, StoreShares) and (falls := cellar.cap_falls(town, table, when.store)):
            yield from cellar.cap_turns(town, table, when.store)
            for which in (0, 1):
                yield _crosses(town, table, (rule, when), falls, which)


def _crosses(town: Town, table: Table, ruled: tuple[Rule, StoreShares], falls: Fraction, which: int) -> int | None:
    """The amount and the cap are each rounded by themselves, so the sum's own second is a few units off."""
    (rule, when), now = ruled, town.economy.time
    rate, there, room = table.rates.get(when.store, NONE), amount_in(town.economy, when.store), cap(town, when.store)

    def past(at: int) -> int:
        """How far the store is over the line, below 0 for under it."""
        return there + moved(rate, now, at) - _of(rule, when, room - moved(falls, now, at))[which] - when.over

    closing, over = rate + falls * (when.share_bp, when.until_bp)[which] / 10_000, past(now) >= 0
    way = -1 if over else 1
    if closing * way <= 0:
        return None
    at = max(now, (reaches(closing, now, -past(now) - 4 * way) or now) - 1)
    while (past(at) >= 0) == over:
        at += 1
    return at


def _step_down(town: Town, queued: StoreShare, falls: Fraction) -> int | None:
    """When a falling cap makes the share one whole thing fewer."""
    room = cap(town, queued.store)
    things = -(-queued.share_bp * (room // QUANTITY_SCALE) // 10_000)
    under = ((things - 1) * 10_000 // queued.share_bp + 1) * QUANTITY_SCALE
    return reaches(falls, town.economy.time, room - under + 1)
