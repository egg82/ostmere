"""What the run's pile holds once the player has stopped the runs (830): iii-8's card over the real sheets."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.cardlife.piles import wanting
from ashfall_app.economy.stores import cap, put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import Send
from ashfall_app.game.doing import Given, do
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.runs.test_run_again import RUN, on, sent_once, without
from tests.game.runs.test_run_waits import holding, town_of
from tests.story.conftest import made

__all__ = ["made"]

ROOTS = StoreId("roots")
LAID = 5 * QUANTITY_SCALE


def waiting_with_a_pile(made: Catalogue) -> Save:
    """Its days are over, clay is short, some of its roots are laid by, and the store has room for them."""
    save = on(without(on(sent_once(made), made, 3 * 24 * HOUR - HOUR), "clay"), made, 2 * HOUR)
    cards = {**save.economy.cards, RUN: replace(save.economy.cards[RUN], pile={ROOTS: LAID})}
    stores = {**save.economy.stores, ROOTS: put(LAID, save.economy.time)}
    return replace(save, economy=replace(save.economy, cards=cards, stores=stores))


def test_stopping_the_runs_puts_what_the_pile_holds_back_at_once_and_none_is_laid_by_again(made: Catalogue) -> None:
    save = waiting_with_a_pile(made)

    given = do(save, made, Send(RUN, ()), Seam())

    assert isinstance(given, Given)
    assert given.save.economy.cards[RUN].pile == {} and holding(given.save, ROOTS) == holding(save, ROOTS) + LAID
    later = on(given.save, made, HOUR)
    assert later.economy.cards[RUN].pile == {} and [c for c, _ in wanting(town_of(later, made)) if c == RUN] == []


def test_what_the_store_has_no_room_for_stays_in_the_runs_pile_and_goes_to_no_other(made: Catalogue) -> None:
    save = waiting_with_a_pile(made)
    room, most = 2 * QUANTITY_SCALE, cap(town_of(save, made), ROOTS)
    save = replace(save, economy=replace(save.economy, stores={**save.economy.stores, ROOTS: put(most - room, save.economy.time)}))

    given = do(save, made, Send(RUN, ()), Seam())

    assert isinstance(given, Given)
    assert holding(given.save, ROOTS) == most and given.save.economy.cards[RUN].pile == {ROOTS: LAID - room}
    assert {c: s.pile for c, s in given.save.economy.cards.items() if c != RUN} == {c: s.pile for c, s in save.economy.cards.items() if c != RUN}
