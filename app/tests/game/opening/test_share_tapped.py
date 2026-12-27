"""A card that a share of the mix began can still be tapped, for all of the hands (ruling 454)."""
from dataclasses import replace

from ashfall_app.design.cards import Again, ByCrew
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.design.records import Screen
from ashfall_app.economy.hands.by_share import can_share
from ashfall_app.economy.state import CardShare, QueuedTap
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.actions import RunMix, SaveMix, Send
from ashfall_app.game.api import Done, act, advance, view
from ashfall_app.game.work import CardTap
from tests.economy.small import HOUR
from tests.game.joined import book, job, start
from tests.game.opening.player import catalogue

SIT, MIX = CardId("sit"), MixId("mine")


def test_the_view_offers_the_tap_until_it_is_made() -> None:
    card = replace(job("sit", 4), stages=None, again=Again.TAP, doer=ByCrew(PersonTarget(PLAYER)), stretch=OPENING)
    made = replace(book(card), screens=(Screen("pages", "town", ALWAYS, {"name": "the town"}),))
    save = start(made)
    for action in (SaveMix(MIX, (CardShare(SIT, 5_000),), "mine"), RunMix(PLAYER, MIX)):
        got = act(save, made, 0, action, save.actions)
        assert isinstance(got, Done)
        save = got.save
    save = advance(save, made, HOUR).save
    assert save.economy.cards[SIT].work is not None and save.economy.days[PLAYER].tap is None
    assert next(c for c in view(save, made).cards if c.card == SIT).one_tap is CardTap.START
    tapped = act(save, made, HOUR, Send(SIT, ()), save.actions)
    assert isinstance(tapped, Done) and tapped.save.economy.days[PLAYER].tap == SIT
    assert next(c for c in view(tapped.save, made).cards if c.card == SIT).one_tap is None
    again = act(tapped.save, made, HOUR, Send(SIT, ()), tapped.save.actions)
    assert isinstance(again, Done) and again.save.economy.orders.queue == (QueuedTap(SIT, times=2, began=0, taps=2),)


def test_every_uncapped_card_of_the_players_time_can_be_in_the_mix_as_on_main() -> None:
    """Main's page and engine both take any card on the hands (its catalog.ts `mixable`, validate/checks.py)."""
    cards = catalogue()[0].cards.values()
    assert {str(card.id) for card in cards if can_share(card) and card.standing is None} == {"cook_roots", "rest"}
