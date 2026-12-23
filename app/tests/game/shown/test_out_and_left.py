"""Two words beside a count (477): what has gone out for want of a store, and what is still standing of what a card cuts down. And a
store that comes by a claim has no rate for the page to write (525)."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import SaysLeft
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Condition, Not
from ashfall_app.design.ids import BeatId, StateId
from ashfall_app.economy.limits.pools import MADE
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from tests.game.late_save import Ids, late_save
from tests.game.shown.random_saves import random_save
from tests.story.conftest import made

__all__ = ["made"]

WOOD = StoreId("dry_wood")
UNFED = 8
"""A random save in which three fires want dry wood and nothing brings any."""


def out(made: Catalogue, save: Save, wood: int = 0) -> list[str]:
    economy = save.economy
    held = replace(save, economy=replace(economy, stores={**economy.stores, WOOD: Segment(economy.time, wood, 0)}))
    [store] = [s for s in wire_view(view(held, made)).stores if s.store == WOOD and s.at_place is None]
    return store.went_out


def test_an_empty_store_says_what_went_out_in_the_order_it_went(made: Catalogue) -> None:
    save = random_save(made, UNFED, False)
    assert out(made, save) == ["the smoking rack", "the hearth", "the camp fire"]
    kept = replace(save, story=replace(save.story, states={**save.story.states, StateId("edward_work"): "fire"}))
    assert out(made, kept) == ["the smoking rack", "the camp fire", "the hearth"]
    assert out(made, save, QUANTITY_SCALE) == []


def test_a_fire_that_still_gets_wood_from_an_empty_store_is_not_out(made: Catalogue) -> None:
    assert out(made, random_save(made, 2, False)) == ["the smoking rack"]
    assert out(made, random_save(made, 1, False)) == []


@pytest.mark.parametrize(("cut", "said"), [(0, "About 60 "), (59, "About 58 "), (48 * 30, None)])
def test_what_is_left_standing_is_on_the_card_that_cuts_it(made: Catalogue, cut: int, said: str | None) -> None:
    save = late_save(Ids.of(made))
    save = replace(save, economy=replace(save.economy, tallies={**save.economy.tallies, f"{MADE}cut_wood": cut * QUANTITY_SCALE}))

    def told(of: Save) -> list[str]:
        [card] = [c for c in view(of, made).cards if c.card == "cut_wood"]
        return [line for line in card.lines if "left standing" in line]
    assert [line[:len(said or "")] for line in told(save)] == ([said] if said else [])
    unseen = {beat: since for beat, since in save.story.seen.items() if beat != BeatId("K1")}
    assert not told(replace(save, story=replace(save.story, seen=unseen)))


def test_a_card_says_what_is_left_when_its_own_field_says_and_in_its_word(made: Catalogue) -> None:
    """`says_left` on the card (528): no card is known by name here."""
    save, cut = late_save(Ids.of(made)), CardId("cut_wood")

    def told(*fields: tuple[Condition, str]) -> list[str]:
        card = made.cards[cut]
        assert card.standing
        own = replace(card, standing=replace(card.standing, says_left=SaysLeft(*fields[0]) if fields else None))
        [shown] = [c for c in view(save, replace(made, cards={**made.cards, cut: own})).cards if c.card == cut]
        return list(shown.lines)
    plain = told()
    assert told((ALWAYS, "trees_left")) == [*plain, "About 60 loads of wood left standing near the camp"]
    assert told((Not(ALWAYS), "trees_left")) == plain
    [other] = [str(s.fields["text"]) for s in made.screens if s.kind == "ui-words" and s.id == "state:queued"]
    assert told((ALWAYS, "queued")) == [*plain, other]


def test_only_what_comes_by_a_claim_has_no_rate_to_write(made: Catalogue) -> None:
    stores = [s for seed in range(6) for s in wire_view(view(random_save(made, seed, False), made)).stores]
    claims = {s.id.removeprefix("item:") for s in made.screens if s.kind == "ui-words" and s.fields.get("comes_by") == "claim"}
    assert {s.store for s in stores if not s.rated} == claims & {s.store for s in stores} >= {"hand_hours", "cart_days"}
    assert any(s.rated for s in stores)
