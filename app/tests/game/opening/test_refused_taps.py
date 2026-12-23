"""A tap in the opening that can't start its card (ruling 463): it is refused with what the card lacks, and the view says the same. After
the opening such a tap is kept until the card can start."""
from dataclasses import replace

import pytest

from ashfall_app.design.cards import Again, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.design.records import Screen
from ashfall_app.economy.cards import Wait
from ashfall_app.economy.state import StoreLevel, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.game.actions import Refusal, Send, SetRules, Why
from ashfall_app.game.api import Done, act, advance, view, visit
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.game.work import CardTap
from tests.economy.small import HOUR
from tests.game.joined import book, job, start, units
from tests.story.small import flag

RACK = CardId("rack")
LONG = 90 * HOUR


def made(opening: bool) -> Catalogue:
    card = job("rack", 1, needs={"ore": 100}, passes=True, stages=None, again=Again.TAP)
    return replace(book(replace(card, stretch=OPENING) if opening else card), screens=(Screen("pages", "town", ALWAYS, {"name": "the town"}),))


def there(catalogue: Catalogue, **stores: int) -> Save:
    return visit(start(catalogue, **stores), catalogue, HOUR, True).save


def shown(save: Save, catalogue: Catalogue) -> tuple[CardTap | None, Refusal | None]:
    card = next(c for c in view(save, catalogue).cards if c.card == RACK)
    return card.one_tap, card.lacks


def test_a_tap_that_is_short_is_refused_with_what_is_missing_and_the_view_says_the_same() -> None:
    catalogue = made(True)
    save = there(catalogue, ore=60)
    got = act(save, catalogue, HOUR, Send(RACK, ()), save.actions)
    assert got == Refusal(Why.SHORT, short=((StoreId("ore"), units(41)),)), "60, and one that came in, less the wall's two"
    assert shown(save, catalogue) == (None, got)


def test_nothing_of_a_refused_tap_is_kept_once_the_store_is_there_with_the_page_closed() -> None:
    catalogue = made(True)
    save = there(catalogue, ore=60)
    assert isinstance(act(save, catalogue, HOUR, Send(RACK, ()), save.actions), Refusal)
    later = advance(save, catalogue, LONG).save
    assert RACK not in later.economy.cards or later.economy.cards[RACK].work is None and later.economy.cards[RACK].stage == 0
    seen = visit(later, catalogue, LONG, True).save
    assert shown(seen, catalogue) == (CardTap.START, None)
    assert isinstance(act(seen, catalogue, LONG, Send(RACK, ()), seen.actions), Done)


def test_one_that_waits_for_something_else_is_refused_with_the_wait() -> None:
    catalogue = made(True)
    card: Card = replace(catalogue.cards[RACK], needs={1: flag("built")})
    catalogue = replace(catalogue, cards={**catalogue.cards, RACK: card})
    save = there(catalogue, ore=200)
    got = act(save, catalogue, HOUR, Send(RACK, ()), save.actions)
    assert got == Refusal(Why.GREYED, waits=(Wait.NEEDS,)) and shown(save, catalogue) == (None, got)


@pytest.mark.parametrize("ore", [60, 200])
def test_after_the_opening_the_tap_is_kept(ore: int) -> None:
    catalogue = made(False)
    save = there(catalogue, ore=ore)
    assert shown(save, catalogue) == (CardTap.START, None)
    got = act(save, catalogue, HOUR, Send(RACK, ()), save.actions)
    assert isinstance(got, Done)
    assert advance(got.save, catalogue, LONG).save.economy.cards[RACK].stage == 1


@pytest.mark.parametrize("opening", [True, False])
def test_a_rule_can_tap_only_a_card_of_the_opening(opening: bool) -> None:
    catalogue = made(opening)
    save = there(catalogue, ore=60)
    rule = TapRule(StoreLevel(StoreId("ore"), False, 5, 9), RACK)
    got = act(save, catalogue, HOUR, SetRules(PLAYER, (rule,)), save.actions)
    if opening:
        assert isinstance(got, Done) and decode(encode(got.save)).economy.days[PLAYER].rules == (rule,)
    else:
        assert got == Refusal(Why.GONE)
