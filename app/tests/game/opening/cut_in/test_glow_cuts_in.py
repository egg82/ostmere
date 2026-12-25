"""A tap of the card that glows takes the hands from what the queue or a rule runs (main's engine/orders/decisions.py, `_glow_cuts_in`)."""
from collections.abc import Callable
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy.state import AmountMark, CardState, OnStore, Queued, QueuedRun, QueuedTap, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Refusal, Send, SetQueue, SetRules, Why
from ashfall_app.game.api import Done, act, advance, view, visit
from ashfall_app.game.save import Save
from tests.economy.small import HAND_HOUR, HOUR, line
from tests.game.joined import start
from tests.game.opening.cut_in.test_cut_in import FIRST, SECOND, at_work, by_entry, by_rule, has_hands, tap, tapped_card
from tests.game.opening.cut_in.test_cut_in import made as jobs_made

RING, CHOP = CardId("ring"), CardId("chop")
NOW = 2 * HOUR
"""What had the hands has had them for an hour, of the three it takes."""
ON, OFF = (OnStore(StoreId("fat"), over, AmountMark(units(100)), AmountMark(units(200))) for over in (False, True))


def made(**ring: object) -> Catalogue:
    """RING glows and is an hour's work, once. CHOP is a line of three hours."""
    got = jobs_made()
    chop = replace(line("chop", {"dry_wood": 1}, None), brings={StoreId("dry_wood"): Fraction(1)}, stretch=OPENING, work_hh=(Case(ALWAYS, Fraction(3)),))
    cards = {card.id: card for card in (tapped_card("ring", 1, **{"stages": 1, "glows": True, **ring}), chop)}
    return replace(got, cards={**got.cards, **cards}, stores=got.stores | {StoreId("dry_wood")})


def rule_off(save: Save) -> Save:
    return replace(save, economy=replace(save.economy, days={PLAYER: replace(save.economy.days[PLAYER], rules=(TapRule(OFF, FIRST),))}))


def queued_job(catalogue: Catalogue) -> Save:
    return by_entry(at_work(catalogue, fullness=9))


def ruled_job(catalogue: Catalogue) -> Save:
    return by_rule(at_work(catalogue, fullness=9))


def line_at_work(catalogue: Catalogue, do: SetQueue | SetRules) -> Save:
    save = visit(start(catalogue, fullness=9, energy=9), catalogue, HOUR, True).save
    got = act(save, catalogue, HOUR, do, save.actions)
    assert isinstance(got, Done) and has_hands(got.save) == CHOP, got
    return visit(got.save, catalogue, NOW, True).save


def queued_line(catalogue: Catalogue) -> Save:
    return line_at_work(catalogue, SetQueue((QueuedRun(CHOP), QueuedTap(SECOND, 1))))


def ruled_line(catalogue: Catalogue) -> Save:
    return line_at_work(catalogue, SetRules(PLAYER, (TapRule(ON, CHOP),)))


def lapsed_line(catalogue: Catalogue) -> Save:
    """A rule's line, whose rule went off meanwhile."""
    save = ruled_line(catalogue)
    day = replace(save.economy.days[PLAYER], rules=(TapRule(OFF, CHOP),), on=())
    return replace(save, economy=replace(save.economy, days={PLAYER: day}))


def lacks(save: Save, catalogue: Catalogue) -> Refusal | None:
    return next(c.lacks for c in view(save, catalogue).cards if c.card == RING)


@pytest.mark.parametrize(("put", "queue"), [(by_entry, (QueuedTap(SECOND, 1), QueuedTap(FIRST, 1))), (by_rule, ()), (rule_off, (QueuedTap(FIRST, 1),))])
def test_it_takes_the_hands_from_a_card_that_an_entry_or_a_rule_has(put: Callable[[Save], Save], queue: tuple[Queued, ...]) -> None:
    """A card whose rule is off goes to the front of the queue, as any job that is cut in on does."""
    catalogue = made()
    save = put(at_work(catalogue, fullness=9))
    assert lacks(save, catalogue) is None
    after = tap(save, catalogue, RING, NOW)
    assert (has_hands(after), after.economy.orders.queue) == (RING, queue)
    work = after.economy.cards[FIRST].work
    assert work is not None and work.start_value == HAND_HOUR


@pytest.mark.parametrize("at_line", [queued_line, ruled_line, lapsed_line])
def test_it_takes_the_hands_from_a_line_which_keeps_its_count_and_gets_no_entry(at_line: Callable[[Catalogue], Save]) -> None:
    catalogue = made()
    save = at_line(catalogue)
    assert lacks(save, catalogue) is None
    after = tap(save, catalogue, RING, NOW)
    assert has_hands(after) == RING
    entry = next((e.done for e in save.economy.orders.queue if isinstance(e, QueuedRun)), save.economy.days[PLAYER].bars.get(CHOP, 0))
    assert entry == HOUR * 1000
    assert (after.economy.orders.queue, after.economy.days[PLAYER].bars) == (save.economy.orders.queue, save.economy.days[PLAYER].bars)


@pytest.mark.parametrize("put", [by_entry, by_rule, rule_off])
def test_a_line_that_waits_half_done_keeps_its_count_when_a_job_is_cut_in_on(put: Callable[[Save], Save]) -> None:
    catalogue, half = made(), {CHOP: HOUR * 1000}
    save = put(at_work(catalogue, fullness=9))
    days = {PLAYER: replace(save.economy.days[PLAYER], bars=half)}
    after = tap(replace(save, economy=replace(save.economy, days=days)), catalogue, RING, NOW)
    assert (has_hands(after), after.economy.days[PLAYER].bars) == (RING, half)


def test_it_does_not_take_them_from_a_card_that_the_player_tapped() -> None:
    catalogue = made()
    save = at_work(catalogue, fullness=9)
    assert act(save, catalogue, NOW, Send(RING, ()), save.actions) == Refusal(Why.BUSY, card=FIRST) == lacks(save, catalogue)


@pytest.mark.parametrize("ring", [{"glows": False}, {"stages": 2}, {"inputs": (Case(ALWAYS, {StoreId("ore"): Fraction(50)}),)}])
def test_nor_does_one_with_no_glow_or_that_was_done_once_or_that_can_not_be_started(ring: dict[str, object]) -> None:
    catalogue = made(**ring)
    save = by_entry(at_work(catalogue, fullness=9))
    if "stages" in ring:
        save = replace(save, economy=replace(save.economy, cards={**save.economy.cards, RING: CardState(stage=1)}))
    got = act(save, catalogue, NOW, Send(RING, ()), save.actions)
    assert isinstance(got, Refusal) and got == lacks(save, catalogue)


@pytest.mark.parametrize("before", [queued_job, ruled_job, queued_line, ruled_line])
def test_a_cut_anywhere_and_a_page_left_open_give_the_same_save(before: Callable[[Catalogue], Save]) -> None:
    """RING has the hands to 3 hours, and what it cut in on has two hours left of its own."""
    catalogue = made()
    cut = tap(before(catalogue), catalogue, RING, NOW)
    end = 6 * HOUR
    whole = advance(cut, catalogue, end).save.economy
    assert whole.cards[RING].stage == 1
    for at in (NOW + 1, 3 * HOUR - 1, 3 * HOUR, 3 * HOUR + 1, 5 * HOUR - 1, 5 * HOUR):
        assert advance(advance(cut, catalogue, at).save, catalogue, end).save.economy == whole
        seen = visit(visit(cut, catalogue, at, True).save, catalogue, end, True).save.economy
        assert (seen.stores, seen.days, seen.orders, seen.cards) == (whole.stores, whole.days, whole.orders, whole.cards)
