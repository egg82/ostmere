"""What Next holds isn't free (SC23, SC81, ruling 885): entries hold in the list's order, and a rule on a store counts only what is free."""
from dataclasses import replace

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import AmountMark, OnStore, QueuedTap, TapRule
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import SetQueue, SetRules
from ashfall_app.game.api import view, visit
from ashfall_app.game.save import Save
from tests.game.opening.cut_in.test_ready_starts import done, kept
from tests.game.opening.player import catalogue

LEAN_TO, LARDER, LAY = CardId("build_lean_to"), CardId("build_larder"), CardId("lay_to_dry")
HEARTH = CardId("clay_hearth")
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


def stoneless(dry: int, damp: int = 0) -> Save:
    """No stones and no mix that gathers any, so the lean-to waits on, for a store and nothing else."""
    economy = bare(dry, damp).economy
    days = {**economy.days, PLAYER: replace(economy.days[PLAYER], active=None)}
    return replace(bare(dry, damp), economy=replace(economy, stores={**economy.stores, STONES: put(0, economy.time)}, days=days))


def over(mark: int) -> OnStore:
    return OnStore(DRY, True, AmountMark(units(mark)), AmountMark(units(mark)))


def test_a_rule_lets_go_at_a_full_store_whatever_next_holds() -> None:
    """Its "until" is past the room with the lean-to's ten on top, and the lean-to has no stones, so it goes on holding."""
    fill = TapRule(OnStore(DRY, False, AmountMark(units(6)), AmountMark(units(1000))), LAY)
    save = done(stoneless(5), SetQueue((QueuedTap(LEAN_TO),)), SetRules(PLAYER, (fill,)))
    assert save.economy.days[PLAYER].on == (0,)
    stores = {**save.economy.stores, DRY: put(units(18), save.economy.time)}
    full = later(replace(save, economy=replace(save.economy, stores=stores)), 1).economy
    assert not full.days[PLAYER].on and full.orders.queue


def test_an_entry_that_waits_for_more_than_stores_holds_nothing() -> None:
    """The clay hearth takes six of the nine dry wood, and nobody has opened it yet. The larder takes four."""
    save = later(done(bare(9), SetQueue((QueuedTap(HEARTH), QueuedTap(LARDER)))), 600)
    assert LARDER in save.economy.cards and save.economy.cards[LARDER].stage == 1
    assert [entry.card for entry in save.economy.orders.queue if isinstance(entry, QueuedTap)] == [HEARTH]


def test_more_of_one_job_holds_its_next_round_alone() -> None:
    """Three of the lean-to ask ten dry wood, not thirty, so four are left for the larder."""
    page = view(done(stoneless(14), SetQueue((QueuedTap(LEAN_TO, times=3),))), catalogue()[0])
    assert next(row for row in page.stores if row.store == DRY).held == ((LEAN_TO, units(10)),)


@pytest.mark.parametrize(("dry", "on"), [(14, ()), (20, (0,))], ids=["all over the mark is held", "enough is free"])
def test_a_rule_at_or_over_does_not_start_on_what_next_holds(dry: int, on: tuple[int, ...]) -> None:
    """Over eight, with the lean-to holding ten of it."""
    save = done(stoneless(dry), SetQueue((QueuedTap(LEAN_TO),)), SetRules(PLAYER, (TapRule(over(8), LAY),)))
    assert save.economy.days[PLAYER].on == on


def test_a_rules_job_spends_what_next_holds() -> None:
    """The lean-to holds all nine of the dry wood, one short of its ten, and the rule on the stones builds the larder from it."""
    stones = OnStore(STONES, True, AmountMark(units(10)), AmountMark(units(10)))
    save = later(done(bare(9), SetQueue((QueuedTap(LEAN_TO),)), SetRules(PLAYER, (TapRule(stones, LARDER),))), 600)
    assert save.economy.cards[LARDER].stage == 1


def test_a_row_says_what_is_kept_and_for_what_and_the_store_says_who_holds_it() -> None:
    """The lean-to waits for one more dry wood, and holds nine that the larder could else start with."""
    page = view(done(bare(9), SetQueue((QueuedTap(LEAN_TO), QueuedTap(LARDER)))), catalogue()[0])
    assert page.queue.rows[1].kept == ((DRY, LEAN_TO),) and not page.queue.rows[0].kept
    assert next(row for row in page.stores if row.store == DRY).held == ((LEAN_TO, units(9)),)
