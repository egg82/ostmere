"""What a gift or a take comes to in a store (EN21). The one place it is worked out: the story fills a scene's lines from it, and
the economy puts the same figure in the store."""
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from fractions import Fraction
from typing import Protocol

from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..conditions import ALWAYS, Condition
from ..effects import Bound, Effect
from ..ids import EffectId, StateId
from ..records import Move


class Holds(Protocol):
    def holds(self, when: Condition) -> bool: ...


@dataclass(frozen=True)
class Held:
    """A store as a move finds it, in engine units."""

    stock: int
    room: int | None
    """The room left, as whoever calls has worked it out: the store's own and what the open builds' piles still want of it. None is a
    store with no cap. Only a move `upto` the room stops at it: what else a scene or an answer brings comes once, whole (847)."""


def comes_to(move: Move, held: Held, count: int = 1, inside: int | None = None) -> int:
    """What goes into the store, below 0 for out of it, in engine units, a part of one rounded down. `count` is the value of the
    state `move.each` names, and `inside` what is in the part of the store that `move.inside` is about. `move.when` isn't looked at."""
    whole = held.stock if inside is None else inside
    whole = whole if move.part else count * QUANTITY_SCALE
    limits = [int(move.amount * whole)]
    if move.takes:
        limits.append(held.stock - int(move.leaves * QUANTITY_SCALE))
    if held.room is not None and move.upto is Bound.ROOM:
        limits.append(held.room)
    if move.upto is Bound.STOCK:
        limits.append(held.stock)
    size = max(0, min(limits))
    return -size if move.takes else size


def in_part(move: Move, held: Held, rates: Mapping[EffectId, Effect], facts: Holds) -> int | None:
    """What is in the part of the store that the move is about, in engine units. None while none of its rates holds."""
    shares = [e.amount for e in (rates[name] for name in move.inside) if facts.holds(e.when) and isinstance(e.amount, Fraction)]
    return int(held.stock * shares[0]) if shares else None


def of_the_whole(move: Move, held: Held, rates: Mapping[EffectId, Effect], facts: Holds) -> Move:
    """A take from a part of a store as the same amount out of the store itself. `facts` are those the scene starts with, since what it
    sets may end the part. Any other move is left as it is."""
    if not move.inside:
        return move
    size = -comes_to(move, held, inside=in_part(move, held, rates, facts) or 0)
    return Move(ALWAYS, move.store, Fraction(size, QUANTITY_SCALE), takes=True)


def come_to(moves: Iterable[Move], store: Callable[[StoreId], Held], count: Callable[[StateId], int]) -> dict[StoreId, int]:
    """What several come to in each store, each finding it as the ones before left it."""
    moved: dict[StoreId, int] = {}
    for move in moves:
        held, so_far = store(move.store), moved.get(move.store, 0)
        now = Held(held.stock + so_far, None if held.room is None else held.room - so_far)
        moved[move.store] = so_far + comes_to(move, now, 1 if move.each is None else count(move.each))
    return moved
