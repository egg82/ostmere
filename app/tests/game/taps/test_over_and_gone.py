"""When a build is finished, by whoever's hands, all of it that still waits goes at once, and the next entry has its turn at that second (SC23)."""
from dataclasses import replace
from fractions import Fraction
from functools import reduce

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Join
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.state import QueuedTap
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.game.actions import SetQueue
from ashfall_app.game.save import Save
from tests.game.taps.test_a_step import FLOOR, done, others
from tests.game.taps.test_a_step import made as steps_made
from tests.game.taps.test_a_step import builds as builds
from tests.game.taps.test_a_step import town as town
from tests.game.taps.test_a_step import whole as whole
from tests.game.taps.test_next_counts import counts, tap
from tests.game.taps.test_tap_a_build import WOOD, did, hands, on, seen

__all__ = ["steps_made", "town"]

STONES = StoreId("stones")


def of_stages(made: Catalogue, stages: int) -> Catalogue:
    """The build has three steps to a stage."""
    card = made.cards[FLOOR]
    return replace(made, cards={**made.cards, FLOOR: replace(card, stages=stages, work_hh=tuple(replace(c, value=Fraction(1, 2)) for c in card.work_hh))})


@pytest.fixture(scope="module")
def made(steps_made: Catalogue) -> Catalogue:
    return of_stages(steps_made, 1)


def twenty(save: Save, made: Catalogue) -> Save:
    """Twenty taps from free hands, as Next has them."""
    return did(save, made, SetQueue((QueuedTap(FLOOR, times=20),)))


def ending(save: Save, made: Catalogue) -> Save:
    """At the very second that the build is finished, which is the first with its stage done."""
    every, later = 900, save
    while every:
        while not state_of((later := on(save, made, every)).economy, FLOOR).stage:
            save = later
        every //= 2
    return later


@pytest.fixture(scope="module")
def helped(town: Save, made: Catalogue) -> Save:
    """Twenty taps of the build and a job behind them, with another on the build."""
    return tap(twenty(others(town, made, FLOOR), made), made, WOOD)


def test_twenty_taps_on_three_steps_go_with_the_build_and_the_next_starts_at_that_second(helped: Save, made: Catalogue) -> None:
    assert seen(helped, made, FLOOR).steps == 3 and counts(helped) == [(FLOOR, 20), (WOOD, 1)]
    over = ending(helped, made)
    assert hands(on(helped, made, over.economy.time - helped.economy.time - 1)) == FLOOR
    assert counts(over) == [(WOOD, 1)] and hands(over) == WOOD


def test_one_long_absence_and_thirty_short_ones_give_one_town(helped: Save, made: Catalogue) -> None:
    once, often = on(helped, made, 30 * 60), reduce(lambda s, _: on(s, made, 60), range(30), helped)
    assert once.economy == often.economy and state_of(once.economy, FLOOR).stage == 1 and counts(once) == []


def test_a_stage_that_ends_takes_nothing_out_while_another_follows(town: Save, steps_made: Catalogue) -> None:
    made = of_stages(steps_made, 2)
    save = tap(twenty(town, made), made, WOOD)
    price = amount_in(town.economy, STONES) - amount_in(save.economy, STONES)
    over = ending(save, made)
    assert price > 0 and hands(over) == FLOOR and counts(over) == [(FLOOR, 17), (WOOD, 1)]
    just = on(save, made, over.economy.time - save.economy.time - 1)
    paid = amount_in(just.economy, STONES) - amount_in(over.economy, STONES)
    assert abs(paid - price) < price // 1000 and done(over, FLOOR) == 0, "but for what is dug in a second"


def test_one_whose_card_closes_under_the_hands_lets_go_and_gives_its_price_back(town: Save, made: Catalogue) -> None:
    before = tap(twenty(town, made), made, WOOD)
    shut = replace(made, cards={**made.cards, FLOOR: replace(made.cards[FLOOR], when=Join(False, ()))})
    after = on(before, shut, 1)
    assert counts(after) == [(WOOD, 1)] and hands(after) == WOOD and state_of(after.economy, FLOOR).work is None
    price = amount_in(town.economy, STONES) - amount_in(before.economy, STONES)
    back = amount_in(after.economy, STONES) - amount_in(before.economy, STONES)
    assert price > 0 and abs(back - price) < price // 1000, "but for what is dug in a second"
