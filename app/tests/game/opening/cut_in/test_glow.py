"""The one card that glows (main's client/src/game/ledger/cues.ts, glowTarget)."""
from collections.abc import Callable
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import PLAYER
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import AmountMark, CardShare, Mix, OnStore, Queued, QueuedTap, TapRule
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import SetQueue, SetRules
from ashfall_app.game.api import Done, act, advance, new_save, view, visit
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.joined import book, start
from tests.game.opening.cut_in.test_cut_in import tap, tapped_card
from tests.game.opening.player import catalogue as real

PLAIN, DEAR, RISE, LATER = (CardId(c) for c in ("plain", "dear", "rise", "later"))


def made(**more: Card) -> Catalogue:
    """In file order: one that has no glow, then three that have. The first of those takes ore, and the next has three stages."""
    cards = {"plain": tapped_card("plain", 3), "dear": tapped_card("dear", 1, inputs=(Case(ALWAYS, {StoreId("ore"): Fraction(5)}),), stages=1, glows=True),
             "rise": tapped_card("rise", 1, stages=3, glows=True), "later": tapped_card("later", 1, stages=1, glows=True)}
    return replace(book(*(cards | more).values()), screens=(Screen("pages", "town", ALWAYS, {"name": "the town"}),))


def glowing(save: Save, catalogue: Catalogue) -> list[CardId]:
    return [c.card for c in view(save, catalogue).cards if c.glows]


def test_only_the_first_marked_card_in_file_order_that_can_be_started_glows() -> None:
    catalogue = made()
    assert glowing(start(catalogue, ore=5), catalogue) == [DEAR]
    assert glowing(start(catalogue), catalogue) == [RISE]


def test_it_goes_on_glowing_while_something_else_has_the_hands() -> None:
    catalogue = made()
    save = tap(start(catalogue), catalogue, PLAIN, 0)
    assert glowing(save, catalogue) == [RISE]


def test_one_that_was_done_once_never_glows_again_though_it_has_stages_left() -> None:
    catalogue = made()
    save = tap(start(catalogue), catalogue, RISE, 0)
    assert glowing(save, catalogue) == [LATER]
    save = advance(save, catalogue, HOUR).save
    assert save.economy.cards[RISE].stage == 1
    assert glowing(save, catalogue) == [LATER]


def in_queue(save: Save, catalogue: Catalogue) -> Save:
    busy = tap(save, catalogue, PLAIN, 0)
    queue: tuple[Queued, ...] = (QueuedTap(RISE, 1),)
    got = act(busy, catalogue, 0, SetQueue(queue), busy.actions)
    assert isinstance(got, Done), got
    return got.save


def in_a_rule(save: Save, catalogue: Catalogue) -> Save:
    got = act(save, catalogue, 0, SetRules(PLAYER, (TapRule(OnStore(StoreId("ore"), True, AmountMark(units(100)), AmountMark(units(90))), RISE),)), save.actions)
    assert isinstance(got, Done), got
    return got.save


def in_a_mix(save: Save, catalogue: Catalogue) -> Save:
    """One that isn't running."""
    return replace(save, economy=replace(save.economy, mixes=(Mix(MixId("m"), "m", (CardShare(RISE, 5000),)),)))


@pytest.mark.parametrize("put", [in_queue, in_a_rule, in_a_mix])
def test_one_that_the_player_has_put_to_work_gives_it_to_the_next(put: Callable[[Save, Catalogue], Save]) -> None:
    catalogue = made()
    assert glowing(put(start(catalogue), catalogue), catalogue) == [LATER]


def test_the_first_of_the_real_ones_glows_as_a_play_begins() -> None:
    catalogue, _ = real()
    save = visit(new_save(catalogue, 7, 0), catalogue, 0, True).save
    assert glowing(save, catalogue) == [next(c.id for c in catalogue.cards.values() if c.glows)]
