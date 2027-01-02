"""EN92: one more job in the same stay crosses the flats once, and a third waits until they are home. The first is told as it is done over there."""
from dataclasses import replace

import pytest

from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import Flow, On, Per
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.cards import send, state_of
from ashfall_app.economy.loop import NOW
from ashfall_app.economy.state import Economy, QueuedTap
from ashfall_app.engine.core.ids import CardId
from tests.economy.cardlife.test_parties import walk
from tests.economy.small import HOUR, OPEN, Played, rate, small
from tests.economy.towns import holding

NAMES = A, B, C = CardId("a"), CardId("b"), CardId("c")


def ends(streets: str, price: int = 1, old: bool = False) -> dict[CardId, tuple[int, int]]:
    """When each that was done set out and was done, in hours, with `b` and `c` behind `a` in Next."""
    cards = [walk(n, inputs={"logs": price if n == B else 1}, crosses=True, street=s) for n, s in zip(NAMES, streets, strict=True)]
    cards = [replace(c, doer=replace(c.doer, come=(PLAYER,), slots=(Case(ALWAYS, 1),))) for c in cards]
    made = small(replace(rate("trip", On.TIME, "logs", 1, Per.EACH), reaches=(Flow.CROSSING,)), cards=tuple(cards))
    economy: Economy = send(holding(logs=5), A, (PLAYER,))
    loop = Played(economy, made, OPEN, NOW)
    loop.run(HOUR)
    trip = state_of(loop.economy, A).trip
    assert trip is not None
    state = replace(state_of(loop.economy, A), trip=replace(trip, back_at=24 * HOUR) if old else trip)
    orders = replace(loop.economy.orders, queue=(QueuedTap(B), QueuedTap(C)))
    loop = Played(replace(loop.economy, orders=orders, cards={**loop.economy.cards, A: state}), made, OPEN, NOW)
    done = dict[CardId, tuple[int, int]]()
    while (told := loop.run(200 * HOUR)) is not None:
        assert told.trip is not None
        done[told.card] = told.trip.left_at // HOUR, told.at // HOUR
    return done


@pytest.mark.parametrize(("streets", "price", "old", "done"), [
    ("sss", 1, False, {A: (0, 36), B: (36, 72)}),
    ("sts", 1, False, {A: (0, 36)}),
    ("sss", 9, False, {A: (0, 36)}),
    ("sss", 1, True, {A: (0, 48)}),
])
def test_the_entry_behind_it_in_that_street_saves_a_crossing(streets: str, price: int, old: bool, done: dict[CardId, tuple[int, int]]) -> None:
    assert ends(streets, price, old) == done
