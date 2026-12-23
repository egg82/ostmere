"""What a gift or a take comes to in a store (EN21). The one place it is worked out: the story fills a scene's lines from it, and
the economy puts the same figure in the store."""
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from fractions import Fraction

from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..conditions import ALWAYS
from ..effects import Bound
from ..ids import StateId
from ..records import Move


@dataclass(frozen=True)
class Held:
    """A store as a move finds it, in engine units."""

    stock: int
    room: int | None
    """What it would still take in, as whoever calls has worked it out: the store's own room and, for a gift, what the open builds'
    piles still want of it as well. None is a store with no cap."""
    part_of: StoreId | None = None
    """The store that this is only a part of."""


def comes_to(move: Move, held: Held, count: int = 1) -> int:
    """What goes into the store, below 0 for out of it, in engine units, a part of one rounded down. `count` is the value of the
    state `move.each` names. `move.when` isn't looked at."""
    whole = held.stock if move.part else count * QUANTITY_SCALE
    limits = [int(move.amount * whole)]
    if move.takes:
        limits.append(held.stock - int(move.leaves * QUANTITY_SCALE))
    if held.room is not None and (not move.takes or move.upto is Bound.ROOM):
        limits.append(held.room)
    if move.upto is Bound.STOCK:
        limits.append(held.stock)
    size = max(0, min(limits))
    return -size if move.takes else size


def of_the_whole(move: Move, held: Held) -> Move:
    """A take from a part of a store as the same amount out of the store itself. What is in the part is read as the scene starts, since
    what the scene sets may end it. Any other move is left as it is."""
    if held.part_of is None:
        return move
    return Move(ALWAYS, held.part_of, Fraction(-comes_to(move, held), QUANTITY_SCALE), takes=True)


def come_to(moves: Iterable[Move], store: Callable[[StoreId], Held], count: Callable[[StateId], int]) -> dict[StoreId, int]:
    """What several come to in each store, each finding it as the ones before left it."""
    moved: dict[StoreId, int] = {}
    for move in moves:
        held, so_far = store(move.store), moved.get(move.store, 0)
        now = Held(held.stock + so_far, None if held.room is None else held.room - so_far)
        moved[move.store] = so_far + comes_to(move, now, 1 if move.each is None else count(move.each))
    return moved
