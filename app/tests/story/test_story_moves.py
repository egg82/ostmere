"""EN21: what a scene gives and takes, on stores that are too small for it."""
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import Bound
from ashfall_app.design.ids import StateId
from ashfall_app.design.records import Move
from ashfall_app.design.scenes.moves import Held, come_to, comes_to
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE

A = StoreId("a")


def move(amount: Fraction | int, takes: bool, *, part: bool = False, leaves: int = 0, upto: Bound | None = None,
         each: str | None = None) -> Move:
    return Move(ALWAYS, A, Fraction(amount), takes, part, Fraction(leaves), upto, None if each is None else StateId(each))


@pytest.mark.parametrize(("what", "stock", "room", "count", "gets"), [
    (move(5, True), 3, None, 1, -3),
    (move(5, True), 9, None, 1, -5),
    (move(1, True, part=True), 3, None, 1, -3),
    (move(Fraction(1, 2), True, part=True), 3, None, 1, Fraction(-3, 2)),
    (move(Fraction(1, 2), True, part=True, leaves=4), 6, None, 1, -2),
    (move(Fraction(1, 2), True, part=True, leaves=4), 3, None, 1, 0),
    (move(5, True, leaves=5), 7, None, 1, -2),
    (move(5, True, upto=Bound.STOCK), 2, None, 1, -2),
    (move(5, False), 0, None, 1, 5),
    (move(5, False), 0, 2, 1, 5),
    (move(5, False, upto=Bound.ROOM), 4, 2, 1, 2),
    (move(5, False), 9, -1, 1, 5),
    (move(5, False, each="n"), 0, None, 3, 15),
    (move(5, True, each="n"), 11, None, 3, -11),
    (move(5, False, each="n"), 0, None, 0, 0),
])
def test_what_one_comes_to(what: Move, stock: int, room: int | None, count: int, gets: Fraction | int) -> None:
    held = Held(stock * ONE, None if room is None else room * ONE)
    assert comes_to(what, held, count) == gets * ONE


def test_a_fraction_of_an_item_is_exact_to_the_unit() -> None:
    assert comes_to(move(Fraction(2, 3), False), Held(0, None)) == ONE * 2 // 3


def test_each_finds_the_store_as_the_one_before_left_it() -> None:
    moves = (move(4, False), move(1, True, part=True), move(3, False, each="n"))
    assert come_to(moves, lambda _: Held(2 * ONE, 5 * ONE), lambda _: 2) == {A: 4 * ONE}


def test_the_sheets_moves_never_take_more_than_is_there(made: Catalogue) -> None:
    moves = [m for b in made.beats.values() for m in b.moves]
    assert len(moves) > 50
    for m in moves:
        for stock in (0, 1, 7 * ONE, 1_000 * ONE):
            got = comes_to(m, Held(stock, 3 * ONE), 2)
            assert (-stock <= got <= 0) if m.takes else 0 <= got and (m.upto is not Bound.ROOM or got <= 3 * ONE), m
