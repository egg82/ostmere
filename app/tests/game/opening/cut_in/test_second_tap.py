"""A tap of a second card while the first has the player's hands (main's invariants 20 and 109)."""
from dataclasses import replace

import pytest

from ashfall_app.design.cards import Again, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.design.records import Screen
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.state import QueuedTap
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.actions import Refusal, Send, Why
from ashfall_app.game.api import Done, act, advance, view, visit
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.joined import book, job, start

FIRST, SECOND = CardId("first"), CardId("second")


def tapped_card(name: str, hours: int) -> Card:
    return replace(job(name, hours), stages=None, again=Again.TAP, stretch=OPENING)


def made() -> Catalogue:
    cards = (tapped_card("first", 3), tapped_card("second", 1))
    return replace(book(*cards), screens=(Screen("pages", "town", ALWAYS, {"name": "the town"}),))


def with_the_first(catalogue: Catalogue) -> Save:
    save = visit(start(catalogue), catalogue, HOUR, True).save
    got = act(save, catalogue, HOUR, Send(FIRST, ()), save.actions)
    assert isinstance(got, Done)
    return got.save


def test_a_tap_that_is_no_cure_waits_in_next_while_another_card_has_the_hands_and_the_view_says_so() -> None:
    catalogue = made()
    save = with_the_first(catalogue)
    assert save.economy.days[PLAYER].tap == FIRST, "the hands are taken"
    second = next(c for c in view(save, catalogue).cards if c.card == SECOND)
    assert (second.one_tap, second.lacks) == (None, Refusal(Why.BUSY, card=FIRST))
    got = act(save, catalogue, HOUR, Send(SECOND, ()), save.actions)
    assert isinstance(got, Done), got
    assert (got.save.economy.days[PLAYER].tap, got.save.economy.orders.queue) == (FIRST, (QueuedTap(FIRST, began=0, taps=1), QueuedTap(SECOND, taps=1)))


@pytest.mark.parametrize("cuts", [(), (2,), (2, 3)])
def test_the_first_keeps_the_hands_to_its_end_and_then_the_second_can_be_tapped(cuts: tuple[int, ...]) -> None:
    catalogue = made()
    save = with_the_first(catalogue)
    for hours in (*cuts, 5):
        save = advance(save, catalogue, hours * HOUR).save
    assert save.economy.cards[FIRST].stage == 1 and state_of(save.economy, SECOND).stage == 0
    assert isinstance(act(visit(save, catalogue, 5 * HOUR, True).save, catalogue, 5 * HOUR, Send(SECOND, ()), save.actions), Done)
