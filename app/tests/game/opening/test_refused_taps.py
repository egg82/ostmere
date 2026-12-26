"""A tap in the opening that can't start its card (ruling 463): it is refused with what the card lacks, and the view says the same. After
the opening such a tap is kept until the card can start."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.api.game.convert_work import card
from ashfall_app.api.game.names import Names
from ashfall_app.api.game.work import Block
from ashfall_app.design.cards import Again, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.design.records import Screen
from ashfall_app.economy.cards import Wait
from ashfall_app.economy.state import AmountMark, OnStore, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.game.actions import Refusal, Send, SetRules, Why
from ashfall_app.game.api import Done, act, advance, view, visit
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.game.work import CardTap, Named
from tests.economy.small import HOUR
from tests.game.joined import book, job, start, units
from tests.game.opening import plays
from tests.game.opening.player import Player, begun, catalogue, stops
from tests.story.small import flag

RACK = CardId("rack")
LONG = 90 * HOUR
EARLY = 100
"""Seconds into the recorded play."""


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
    assert got == Refusal(Why.GREYED, waits=(Wait.NEEDS,), card=RACK) and shown(save, catalogue) == (None, got)


def sent(save: Save, catalogue: Catalogue) -> Block | None:
    seen = view(save, catalogue)
    rack = next(c for c in seen.cards if c.card == RACK)
    return card(Names(replace(seen, names={**seen.names, (Named.CARD, RACK): "the rack"})), rack).blocked


def test_the_wire_says_what_is_short_by_name_and_what_it_waits_for() -> None:
    catalogue = made(True)
    words = (Screen("ui-words", "item:ore", ALWAYS, {"text": "ore"}), Screen("ui-words", "state:cant_now", ALWAYS, {"text": "Not now"}))
    catalogue = replace(catalogue, screens=(*catalogue.screens, *words))
    short = sent(there(catalogue, ore=60), catalogue)
    assert short and (short.reason, [(a.name, a.units) for a in short.short], short.waits_for) == (None, [("ore", units(41))], [])
    assert sent(there(catalogue, ore=200), catalogue) is None
    waiting = replace(catalogue, cards={**catalogue.cards, RACK: replace(catalogue.cards[RACK], needs={1: flag("built")})})
    kept = sent(there(waiting, ore=200), waiting)
    assert kept and (kept.reason, kept.short, kept.waits_for) == ("Not now", [], [Wait.NEEDS])


@pytest.mark.parametrize("ore", [60, 200])
def test_after_the_opening_the_tap_is_kept(ore: int) -> None:
    """Of a job on Tasks. An everyday one is refused as in the opening (854)."""
    catalogue = made(False)
    catalogue = replace(catalogue, cards={**catalogue.cards, RACK: replace(catalogue.cards[RACK], on_tasks=True)})
    save = there(catalogue, ore=ore)
    assert shown(save, catalogue) == (CardTap.START, None)
    got = act(save, catalogue, HOUR, Send(RACK, ()), save.actions)
    assert isinstance(got, Done)
    assert advance(got.save, catalogue, LONG).save.economy.cards[RACK].stage == 1


def test_after_the_opening_an_everyday_job_that_is_short_is_refused_too() -> None:
    catalogue = made(False)
    save = there(catalogue, ore=60)
    got = act(save, catalogue, HOUR, Send(RACK, ()), save.actions)
    assert got == Refusal(Why.SHORT, short=((StoreId("ore"), units(41)),)) and shown(save, catalogue) == (None, got)


@pytest.mark.parametrize("opening", [True, False])
def test_a_rule_can_tap_only_a_card_of_the_opening(opening: bool) -> None:
    catalogue = made(opening)
    save = there(catalogue, ore=60)
    rule = TapRule(OnStore(StoreId("ore"), False, AmountMark(5), AmountMark(9)), RACK)
    got = act(save, catalogue, HOUR, SetRules(PLAYER, (rule,)), save.actions)
    if opening:
        assert isinstance(got, Done) and decode(encode(got.save)).economy.days[PLAYER].rules == (rule,)
    else:
        assert got == Refusal(Why.NOT_OPENING)


@pytest.fixture(scope="session")
def early() -> Player:
    """The recorded play, for as long as it takes to have a card that waits. The time gate times a shared fixture by itself."""
    player = begun(catalogue()[0])
    stops(player, (r for r in plays.rows("base") if r["kind"] == "act" and r["at"] <= EARLY), EARLY)
    return player


def test_every_card_of_the_real_opening_that_lacks_something_says_so_on_the_wire(early: Player) -> None:
    seen = view(early.save, early.made)
    sent = {c.card: c for c in wire_view(seen).cards}
    lacking = {c.card: c.lacks for c in seen.cards if c.lacks}
    assert lacking, "some card on screen waits for something by then"
    for name, lacks in lacking.items():
        blocked = sent[name].blocked
        assert blocked and sent[name].one_tap is None and blocked.waits_for == list(lacks.waits)
        assert [(a.store, a.units) for a in blocked.short] == list(lacks.short) and (blocked.short or blocked.unmet or blocked.reason)
