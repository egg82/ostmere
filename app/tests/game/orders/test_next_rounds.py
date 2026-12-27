"""What an entry of Next holds while its job is under way, and when its output is full (SC23, SC81)."""
from collections.abc import Sequence
from dataclasses import replace

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import CardState, QueuedRun, QueuedTap
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import SetQueue
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from tests.game.opening.cut_in.test_ready_starts import done
from tests.game.opening.player import catalogue
from tests.game.orders.test_next_holds import DAMP, bare, later, stoneless

WEAVE, COOK, SCREEN, SMOKE = CardId("weave_wattle"), CardId("cook_roots"), CardId("screen_fire"), CardId("smoke_roots")
ROOTS, WATTLE = StoreId("roots"), StoreId("wattle")


@pytest.fixture(scope="module", autouse=True)
def sheets() -> None:
    """Timed apart from the checks: the first to ask compiles them."""
    catalogue()


def stocked(entry: QueuedTap | QueuedRun, wattle: int = 0) -> Save:
    """60 damp wood, 30 roots, and `entry` in Next."""
    save = bare(9, 60)
    now = save.economy.time
    stores = {**save.economy.stores, ROOTS: put(units(30), now), WATTLE: put(units(wattle), now)}
    return done(replace(save, economy=replace(save.economy, stores=stores)), SetQueue((entry,)))


def holds(save: Save, store: StoreId) -> Sequence[tuple[CardId, int]]:
    return next(row for row in view(save, catalogue()[0]).stores if row.store == store).held


# A round of the roots takes 3, and each of the first three takes about 4 s. A round of the wattle makes 1 in 180 s and takes 18 damp wood.
UNDER_WAY = [
    pytest.param(QueuedTap(COOK, times=3), ROOTS, 1, ((COOK, units(3)),), id="tap: the next of three"),
    pytest.param(QueuedTap(COOK), ROOTS, 1, (), id="tap: the only one"),
    pytest.param(QueuedRun(WEAVE, times=3), DAMP, 60, ((WEAVE, units(18)),), id="run: the next of three"),
    pytest.param(QueuedRun(WEAVE), DAMP, 60, (), id="run: the only one"),
]


@pytest.mark.parametrize(("entry", "store", "seconds", "held"), UNDER_WAY)
def test_more_of_one_job_holds_its_next_round_while_one_is_under_way(entry: QueuedTap | QueuedRun, store: StoreId, seconds: int, held: tuple[tuple[CardId, int], ...]) -> None:
    save = later(stocked(entry), seconds)
    assert save.economy.days[PLAYER].tap == entry.card, "a round is under way"
    assert holds(save, store) == held


# 210 s is 30 s into the second round of wattle, and 390 s is 30 s into the third.
AWAY = [
    pytest.param(QueuedTap(COOK, times=3), ROOTS, 6, ((COOK, units(3)),), id="tap: in the second round"),
    pytest.param(QueuedTap(COOK, times=3), ROOTS, 9, (), id="tap: in the last"),
    pytest.param(QueuedRun(WEAVE, times=3), DAMP, 210, ((WEAVE, units(18)),), id="run: in the second round"),
    pytest.param(QueuedRun(WEAVE, times=3), DAMP, 390, (), id="run: in the last"),
]


@pytest.mark.parametrize(("entry", "store", "seconds", "held"), AWAY)
def test_the_next_round_is_held_while_the_player_is_away(entry: QueuedTap | QueuedRun, store: StoreId, seconds: int, held: tuple[tuple[CardId, int], ...]) -> None:
    """Nothing is asked of the game from the start of Next to then."""
    save = later(stocked(entry), seconds)
    assert save.economy.days[PLAYER].tap == entry.card, "a round is under way"
    assert holds(save, store) == held


@pytest.mark.parametrize(("wattle", "held"), [(24, ()), (0, ((WEAVE, units(9)),))], ids=["no room", "room"])
def test_an_entry_whose_output_has_no_room_holds_nothing(wattle: int, held: tuple[tuple[CardId, int], ...]) -> None:
    """A round of the wattle takes 18 damp wood and there are 9, so it waits either way. The store of wattle takes 24. The screen is
    up, so no build wants the wattle: what a build wants always has room."""
    save = stoneless(9, 9)
    now = save.economy.time
    stores = {**save.economy.stores, WATTLE: put(units(wattle), now)}
    cards = {**save.economy.cards, SCREEN: CardState(stage=catalogue()[0].cards[SCREEN].stages or 0)}
    queued = done(replace(save, economy=replace(save.economy, stores=stores, cards=cards)), SetQueue((QueuedRun(WEAVE),)))
    assert holds(queued, DAMP) == held


def test_the_row_under_way_says_of_no_store_that_it_is_kept() -> None:
    """The roots to smoke stand above a round that took 3 of 5: they hold the 2 left, so the next one's 3 aren't there."""
    save = stoneless(9, 1)
    stores = {**save.economy.stores, ROOTS: put(units(5), save.economy.time)}
    economy = later(done(replace(save, economy=replace(save.economy, stores=stores)), SetQueue((QueuedTap(COOK, times=2),))), 1).economy
    queue = (QueuedTap(SMOKE), *economy.orders.queue)
    page = view(replace(save, economy=replace(economy, orders=replace(economy.orders, queue=queue))), catalogue()[0])
    assert economy.days[PLAYER].tap == COOK and not page.queue.rows[1].kept
