"""SC81: a party in Next gathers its price and pays it once. One that an answer sends leaves by itself, and the player's own trip never does."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import ByParty
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import PLAYER, PersonId
from ashfall_app.economy.cardlife.parties import leaves_now
from ashfall_app.economy.hands.cut_in import queued
from ashfall_app.economy.state import QueuedTap
from ashfall_app.economy.steps import Sent, apply
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.hands.test_hands import mix, town
from tests.economy.small import HOUR, OPEN, Played, card, line, small, through, units
from tests.economy.test_full_stores import pile

STONE, CART, PRICE = StoreId("stone"), CardId("cart"), 40


def cart(goes: PersonId, answered: bool) -> Played:
    """Eight stones an hour come in."""
    job = replace(card("cart", {"stone": PRICE}), doer=ByParty((Case(ALWAYS, 1),), 1, (goes,), (goes,) if answered else (), ALWAYS, ()))
    made = small(cards=(line("dig", {"stone": 4}), job), stores=("stone",), mouths=1)
    loop = town(made, mix("all", dig=10_000), days={PLAYER: "all"}, stone=0)
    economy = replace(loop.economy, orders=replace(loop.economy.orders, queue=(QueuedTap(CART, answered=answered),)))
    return Played(economy, made, OPEN, replace(loop.asks, leaves=leaves_now))


def all_of(loop: Played) -> Fraction:
    return amount_in(loop.economy, STONE) + units(1) * pile(loop.economy, "cart")


@pytest.mark.parametrize("answered", [True, False])
def test_it_is_paid_once(answered: bool) -> None:
    loop, twin = cart(PersonId("m0") if answered else PLAYER, answered), cart(PLAYER, False)
    for _ in range(6):
        through(loop, loop.economy.time + HOUR)
        through(twin, twin.economy.time + HOUR)
    if not answered:
        assert pile(loop.economy, "cart") == PRICE and not loop.economy.cards[CART].stage, "it gathers, and waits for the press"
        assert queued(loop.now().town, (), False).stores[STONE].start_value == all_of(loop), "taken out, the pile goes back whole"
        loop.economy = apply(loop.economy, loop.plan.catalogue, loop.live, (Sent(CART, (PLAYER,)),)).economy
        through(loop, loop.economy.time)
    assert loop.economy.cards[CART].stage == 1 and not loop.economy.orders.queue
    assert all_of(loop) == all_of(twin) - units(PRICE)
