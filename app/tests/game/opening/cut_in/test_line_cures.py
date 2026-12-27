"""Start on a line that cures a need, while something else has the hands (main's design/orders/cure-cut-in.txt, "CURE CUT-IN")."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy.state import AmountMark, OnStore, Queued, QueuedRun, QueuedTap, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Refusal, Send, SetQueue, SetRules, Why
from ashfall_app.game.api import Done, act, advance, view, visit
from ashfall_app.game.save import Save
from tests.economy.small import HAND_HOUR, HOUR, line
from tests.game.opening.cut_in.test_cut_in import FIRST, NAP, SECOND, at_work, has_hands
from tests.game.opening.cut_in.test_cut_in import made as jobs_made

BREW, CHOP = CardId("brew"), CardId("chop")
NOW = 2 * HOUR
"""The first job has had the hands for an hour, of the three it takes."""


def made(**takes: int) -> Catalogue:
    """BREW is an hour's work and fills the store that is low. CHOP is another line, and fills none."""
    got = jobs_made()
    lines = (replace(line(name, {store: 1}, takes if name == "brew" else None), brings={StoreId(store): Fraction(1)}, stretch=OPENING, work_hh=(Case(ALWAYS, Fraction(1)),))
             for name, store in (("brew", "fullness"), ("chop", "dry_wood")))
    return replace(got, cards={**got.cards, **{card.id: card for card in lines}}, stores=got.stores | {StoreId("dry_wood")})


def start_on(save: Save, catalogue: Catalogue, card: CardId, *then: Queued) -> Done | Refusal:
    return act(save, catalogue, save.economy.time, SetQueue((QueuedRun(card), *then), tapped=True), save.actions)


def cut(catalogue: Catalogue, *then: Queued) -> Save:
    got = start_on(at_work(catalogue), catalogue, BREW, *then)
    assert isinstance(got, Done), got
    return got.save


def test_it_takes_the_hands_and_the_job_stands_right_behind_it_with_what_was_done() -> None:
    catalogue, waits = made(), QueuedTap(SECOND)
    save = cut(catalogue, waits)
    assert has_hands(save) == BREW
    assert save.economy.orders.queue == (QueuedRun(BREW, taps=1), QueuedTap(FIRST, taps=1), waits)
    work = save.economy.cards[FIRST].work
    assert work is not None and work.start_value == HAND_HOUR


@pytest.mark.parametrize("cuts", [(), (3 * HOUR - 1,), (3 * HOUR,), (3 * HOUR + 1, 4 * HOUR)])
def test_the_job_has_the_hands_again_after_it_and_a_cut_anywhere_gives_the_same_save(cuts: tuple[int, ...]) -> None:
    catalogue = made()
    save = cut(catalogue)
    whole = advance(save, catalogue, 5 * HOUR).save
    for at in cuts:
        save = advance(save, catalogue, at).save
        assert has_hands(save) == (BREW if at < 3 * HOUR else FIRST)
    assert advance(save, catalogue, 5 * HOUR).save.economy == whole.economy
    assert whole.economy.cards[FIRST].stage == 1 and whole.economy.orders.queue == ()


def test_a_line_that_was_only_put_in_the_queue_waits_for_the_job() -> None:
    catalogue = made()
    save = at_work(catalogue)
    got = act(save, catalogue, NOW, SetQueue((QueuedRun(BREW),)), save.actions)
    assert isinstance(got, Done) and has_hands(got.save) == FIRST
    assert got.save.economy.orders.queue == (QueuedTap(FIRST, began=0, taps=1), QueuedRun(BREW)), "the one under way can't be taken out"


def test_it_cuts_in_on_a_rules_run_of_another_line_which_keeps_its_count() -> None:
    catalogue = made()
    save = at_work(catalogue)
    save = replace(save, economy=replace(save.economy, cards={}, orders=replace(save.economy.orders, queue=()),
                                         days={PLAYER: replace(save.economy.days[PLAYER], tap=None)}))
    got = act(save, catalogue, NOW, SetRules(PLAYER, (TapRule(OnStore(StoreId("fat"), False, AmountMark(units(100)), AmountMark(units(200))), CHOP),)), save.actions)
    assert isinstance(got, Done) and has_hands(got.save) == CHOP
    save = advance(got.save, catalogue, NOW + 600).save
    count = save.economy.days[PLAYER].bars
    after = start_on(save, catalogue, BREW)
    assert isinstance(after, Done) and has_hands(after.save) == BREW
    assert count[CHOP] > 0 and after.save.economy.days[PLAYER].bars == count and after.save.economy.orders.queue == (QueuedRun(BREW, taps=1),)


def lacks(save: Save, catalogue: Catalogue, card: CardId) -> Refusal | None:
    return next(c.lacks for c in view(save, catalogue).cards if c.card == card)


@pytest.mark.parametrize(("fullness", "card", "takes"), [(9, BREW, {}), (1, CHOP, {}), (1, BREW, {"ore": 50})])
def test_one_whose_need_does_not_show_or_that_cures_none_or_can_not_begin_waits_in_next_as_the_view_says(
        fullness: int, card: CardId, takes: dict[str, int]) -> None:
    catalogue = made(**takes)
    save = at_work(catalogue, fullness=fullness)
    assert lacks(save, catalogue, card) == Refusal(Why.BUSY, card=FIRST)
    got = start_on(save, catalogue, card)
    assert isinstance(got, Done), got
    assert (has_hands(got.save), got.save.economy.orders.queue) == (FIRST, (QueuedTap(FIRST, began=0, taps=1), QueuedRun(card, taps=1)))
    assert lacks(at_work(made()), made(), BREW) is None


def test_it_does_not_cut_in_on_another_cure() -> None:
    catalogue = made()
    save = at_work(catalogue, energy=1)
    nap = act(save, catalogue, NOW, Send(NAP, ()), save.actions)
    assert isinstance(nap, Done) and has_hands(nap.save) == NAP
    assert lacks(nap.save, catalogue, BREW) == Refusal(Why.BUSY, card=NAP)
    got = start_on(nap.save, catalogue, BREW, *nap.save.economy.orders.queue)
    assert isinstance(got, Done), got
    assert (has_hands(got.save), got.save.economy.orders.queue) == (NAP, (QueuedTap(NAP, began=0, taps=1), QueuedTap(FIRST, taps=1), QueuedRun(BREW, taps=1)))


def test_a_tap_is_of_a_line_that_stands_first() -> None:
    catalogue = made()
    save = at_work(catalogue)
    for queue in ((), (QueuedTap(SECOND), QueuedRun(BREW))):
        assert act(save, catalogue, NOW, SetQueue(queue, tapped=True), save.actions) == Refusal(Why.BAD_SHAPE)


def test_a_page_left_open_and_one_closed_give_the_same_save() -> None:
    catalogue, end = made(), 6 * HOUR
    save = cut(catalogue)
    whole = advance(save, catalogue, end).save.economy
    for at in (NOW + 1, 3 * HOUR - 1, 3 * HOUR, 3 * HOUR + 1, 5 * HOUR - 1, 5 * HOUR):
        seen = visit(visit(save, catalogue, at, True).save, catalogue, end, True).save.economy
        assert (seen.stores, seen.days, seen.orders, seen.cards) == (whole.stores, whole.days, whole.orders, whole.cards)
