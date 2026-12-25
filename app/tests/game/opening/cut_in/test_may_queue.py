"""Which cards of the opening can be put into Next, whether or not anybody can say when they start (SC22)."""
from dataclasses import replace
from random import Random

import pytest

from ashfall_app.design.ids import OPENING, PLAYER, BeatId
from ashfall_app.economy.state import CardState, Day, QueuedRun
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import new_save, view
from ashfall_app.game.calendar import DAY
from ashfall_app.game.save import Save
from ashfall_app.game.views.choices import CardView
from ashfall_app.story.state import Since
from tests.game.opening.player import catalogue

SCREEN, LINE, LATER = CardId("screen_fire"), CardId("woodcutting"), CardId("n1_cut")
"""LATER stands in for LINE once every beat is over."""


def town(seed: int, busy: bool, every: bool = False) -> Save:
    """Some of the opening's beats are over and of its glowing cards done, or `every` one, and the stores hold little."""
    made, roll = catalogue()[0], Random(seed)
    save = new_save(made, 7, DAY)
    beats = [b.id for b in made.beats.values() if b.stretch == OPENING]
    seen = {**save.story.seen, **{BeatId(b): Since(0, 1) for b in beats if every or roll.random() < 0.8}}
    stores = {**save.economy.stores, **{s: put(units(roll.choice((0, 0, 1, 6, 40))), 0) for s in made.stores if s in made.shown_stores}}
    done = {c.id: CardState(stage=1) for c in made.cards.values() if c.stretch == OPENING and c.id != SCREEN and (c.glows or c.id == "evening") and (every or roll.random() < 0.6)}
    economy = replace(save.economy, stores=stores, cards={**save.economy.cards, **done})
    if busy:
        line = LATER if every else LINE
        economy = replace(economy, orders=replace(economy.orders, queue=(QueuedRun(line),)), days={**economy.days, PLAYER: Day(None, tap=line)})
    return replace(save, economy=economy, story=replace(save.story, seen=seen))


def cards(save: Save) -> dict[CardId, CardView]:
    return {c.card: c for c in view(save, catalogue()[0]).cards}


def rid(save: Save, card: CardView) -> Save:
    """With the hands free, all that the card takes and room for what it makes."""
    line = catalogue()[0].cards[card.card].standing
    full = {store: put(units(500), 0) for store, _, _ in card.inputs} | {store: put(0, 0) for store, _ in (line.makes if line else ())}
    economy = replace(save.economy, stores={**save.economy.stores, **full}, orders=replace(save.economy.orders, queue=()), days={})
    return replace(save, economy=economy)


@pytest.mark.parametrize("busy", [False, True])
def test_the_screen_that_lacks_only_wattle_may_be_queued_with_nobody_weaving(busy: bool) -> None:
    save = town(1, busy, every=True)
    save = replace(save, economy=replace(save.economy, stores={**save.economy.stores, StoreId("wattle"): put(units(3), 0), StoreId("stones"): put(units(12), 0)}))
    card = cards(save)[SCREEN]
    assert card.may_queue and card.opens_at is None and card.lacks is not None


def test_one_that_waits_for_the_hands_alone_says_when_they_are_free() -> None:
    save = town(1, True, every=True)
    save = replace(save, economy=replace(save.economy, stores={**save.economy.stores, StoreId("wattle"): put(units(24), 0), StoreId("stones"): put(units(12), 0)}))
    card = cards(save)[SCREEN]
    assert card.may_queue and card.opens_at is not None and card.opens_at > save.economy.time


@pytest.mark.parametrize("busy", [False, True])
@pytest.mark.parametrize("seed", range(6))
def test_every_card_that_only_stores_and_hands_keep_from_starting_may_be_queued_and_no_other(seed: int, busy: bool) -> None:
    save = town(seed, busy)
    shown = [card for card in cards(save).values() if card.queue_as is not None]
    assert shown
    for card in shown:
        now = card.lacks is None
        assert card.may_queue is (not now and cards(rid(save, card))[card.card].lacks is None), card.card
        assert card.opens_at is None or card.may_queue, card.card


def test_the_states_hold_cards_of_every_kind() -> None:
    told = [(c.may_queue, c.opens_at is None, c.lacks is None) for seed in range(6) for busy in (False, True)
            for c in cards(town(seed, busy)).values() if c.queue_as is not None]
    assert {(True, True, False), (False, True, False), (False, True, True)} <= set(told)


def test_the_wood_to_lay_may_be_queued_with_no_damp_wood_and_nobody_gathering_it() -> None:
    save = town(1, False, every=True)
    save = replace(save, economy=replace(save.economy, stores={**save.economy.stores, StoreId("damp_wood"): put(0, 0)}))
    card = cards(save)[CardId("lay_to_dry")]
    assert card.may_queue and card.opens_at is None and card.lacks is not None
