"""A row of Next says what it lacks, in the figures its card prints, and nothing for one that has the hands (672)."""
from dataclasses import replace

from ashfall_app.economy.state import CardState, QueuedRun, QueuedTap
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from ashfall_app.game.screen import View
from ashfall_app.game.work import Named
from tests.game.opening.cut_in.test_may_queue import LINE, SCREEN, town
from tests.game.opening.player import catalogue

WATTLE, STONES = StoreId("wattle"), StoreId("stones")


def queued(save: Save, wattle: int, piled: int = 0) -> View:
    """The screen second in Next, behind a line that has the hands."""
    stores = {**save.economy.stores, WATTLE: put(units(wattle), 0), STONES: put(units(12), 0)}
    screen = CardState(pile={WATTLE: units(piled)} if piled else {})
    economy = replace(save.economy, stores=stores, cards={**save.economy.cards, SCREEN: screen},
                      orders=replace(save.economy.orders, queue=(QueuedRun(LINE), QueuedTap(SCREEN, 1))))
    return view(replace(save, economy=economy), catalogue()[0])


def test_the_row_says_the_store_what_there_is_and_what_it_needs() -> None:
    shown = queued(town(1, True, every=True), 3)
    line, screen = shown.queue.rows
    card = next(c for c in shown.cards if c.card == SCREEN)
    [(_, have, need)] = [row for row in card.inputs if row[0] == WATTLE]
    assert screen.lacks == ((WATTLE, have, need),) and (have, need) == (units(3), units(24))
    assert line.lacks == () and shown.names[Named.STORE, WATTLE]


def test_what_is_laid_by_counts_and_is_said() -> None:
    screen = queued(town(1, True, every=True), 3, piled=5).queue.rows[1]
    assert screen.lacks == ((WATTLE, units(8), units(24)),) and screen.laid == {WATTLE: units(5)}


def test_one_that_lacks_nothing_says_nothing() -> None:
    assert queued(town(1, True, every=True), 24).queue.rows[1].lacks == ()
