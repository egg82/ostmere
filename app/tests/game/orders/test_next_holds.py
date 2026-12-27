"""What Next holds isn't free (SC23, SC81, ruling 885): entries hold in the list's order, and a rule on a store counts only what is free."""
from dataclasses import replace

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import AmountMark, OnStore, QueuedTap, TapRule
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import SetQueue, SetRules
from ashfall_app.game.api import visit
from ashfall_app.game.save import Save
from tests.game.opening.cut_in.test_ready_starts import done, kept
from tests.game.opening.player import catalogue

LEAN_TO, LARDER, LAY = CardId("build_lean_to"), CardId("build_larder"), CardId("lay_to_dry")
DRY, DAMP, STONES = StoreId("dry_wood"), StoreId("damp_wood"), StoreId("stones")
LOW = OnStore(DRY, False, AmountMark(units(6)), AmountMark(units(6)))
FIRST = 9200


@pytest.fixture(scope="module", autouse=True)
def sheets() -> None:
    """Timed apart from the checks: the first to ask compiles them."""
    catalogue()


def bare(dry: int, damp: int = 0) -> Save:
    """Neither the lean-to (10 dry wood) nor the larder (4 dry wood) is built, and there is that much to lay."""
    save = kept(FIRST)
    now = save.economy.time
    stores = {**save.economy.stores, DRY: put(units(dry), now), DAMP: put(units(damp), now), STONES: put(units(64), now)}
    cards = {card: state for card, state in save.economy.cards.items() if card not in (LEAN_TO, LARDER)}
    return visit(replace(save, economy=replace(save.economy, stores=stores, cards=cards)), catalogue()[0], now, False).save


def later(save: Save, seconds: int) -> Save:
    return visit(save, catalogue()[0], save.economy.time + seconds, False).save


def test_a_rule_fills_the_store_until_the_build_in_next_has_all_it_takes() -> None:
    """Six dry wood is what the rule's mark asks, and the lean-to takes ten."""
    save = done(bare(6, 64), SetRules(PLAYER, (TapRule(LOW, LAY),)), SetQueue((QueuedTap(LEAN_TO),)))
    assert save.economy.days[PLAYER].on == (0,) and save.economy.cards[LAY].ends is not None, "the rule lays wood"
    built = later(save, 3600)
    assert built.economy.cards[LEAN_TO].stage == 1 and not built.economy.orders.queue


@pytest.mark.parametrize(("dry", "stage"), [(9, 0), (20, 1)], ids=["the one above needs it all", "enough for both"])
def test_an_entry_below_takes_only_what_leaves_enough_for_all_above_it(dry: int, stage: int) -> None:
    save = later(done(bare(dry), SetQueue((QueuedTap(LEAN_TO), QueuedTap(LARDER)))), 600)
    assert (save.economy.cards[LARDER].stage if LARDER in save.economy.cards else 0) == stage
