"""Two words beside a count (477): what has gone out for want of a store, and what is still standing of what a card cuts down. And a
store that comes by a claim has no rate for the page to write (525)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.api.game.around import Store as WireStore
from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import SaysLeft
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Condition, Not
from ashfall_app.design.ids import BeatId, StateId, StretchId
from ashfall_app.economy.limits.pools import MADE
from ashfall_app.economy.loads.lying import count_of
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.api import view
from ashfall_app.game.joint import settled
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from tests.game.late_save import Ids, late_save
from tests.game.past_opening import past_opening
from tests.game.shown.random_saves import random_save
from tests.story import small
from tests.story.conftest import made

__all__ = ["made"]

WOOD, DAMP, WALL = StoreId("dry_wood"), StoreId("damp_wood"), CardId("drying_wall")


def fires(made: Catalogue, damp_wood: int = 0) -> Save:
    """Three fires want dry wood: the camp fire, the hearth and the smoking rack. With damp wood there, a load lies on the wall."""
    save = past_opening(small.new(made), made)
    opened = frozenset(StretchId(s) for s in ("i-0", "i-1", "i-2"))
    save = replace(save, story=replace(save.story, opened=opened))
    damp = Segment(save.economy.time, damp_wood * QUANTITY_SCALE, 0)
    load = {count_of(made.cards[WALL]): Segment(save.economy.time, 3 * QUANTITY_SCALE, 0)} if damp_wood else {}
    economy = replace(save.economy, cards={**save.economy.cards, CardId("clay_hearth"): CardState(1)}, stores={**save.economy.stores, DAMP: damp, **load})
    return settled(replace(save, economy=economy), made, Seam())


def wall_dries(made: Catalogue, an_hour: int) -> Catalogue:
    """The drying wall, which brings the dry wood here, at a rate of the test's own."""
    wall = made.cards[WALL]
    assert wall.standing
    return replace(made, cards={**made.cards, WALL: replace(wall, standing=replace(wall.standing, by_itself=Fraction(an_hour)))})


def out(made: Catalogue, save: Save, wood: int = 0) -> list[str]:
    economy = save.economy
    held = replace(save, economy=replace(economy, stores={**economy.stores, WOOD: Segment(economy.time, wood, 0)}))
    [store] = [s for s in wire_view(view(held, made)).stores if s.store == WOOD and s.at_place is None]
    return store.went_out


def test_an_empty_store_says_what_went_out_in_the_order_it_went(made: Catalogue) -> None:
    save = fires(made)   # no load lies on the wall, so nothing brings any
    assert out(made, save) == ["the smoking rack", "most of the fire in the hearth", "the camp fire"]
    kept = replace(save, story=replace(save.story, states={**save.story.states, StateId("edward_work"): "fire"}))
    assert out(made, kept) == ["the smoking rack", "the camp fire", "most of the fire in the hearth"]
    assert out(made, save, QUANTITY_SCALE) == []


def test_a_fire_that_still_gets_wood_from_an_empty_store_is_not_out(made: Catalogue) -> None:
    save = fires(made, 100)
    assert out(wall_dries(made, 3), save) == ["the smoking rack"]
    assert out(wall_dries(made, 6), save) == []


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


@pytest.mark.parametrize(("when", "word"), [(ALWAYS, "trees_left"), (Not(ALWAYS), "trees_left"), (ALWAYS, "queued")])
def test_a_card_says_what_is_left_when_its_own_field_says_and_in_its_word(made: Catalogue, when: Condition, word: str) -> None:
    """`says_left` on the card (528): no card is known by name here."""
    save, cut = late_save(Ids.of(made)), CardId("cut_wood")

    def told(*fields: tuple[Condition, str]) -> list[str]:
        card = made.cards[cut]
        assert card.standing
        own = replace(card, standing=replace(card.standing, says_left=SaysLeft(*fields[0]) if fields else None))
        [shown] = [c for c in view(save, replace(made, cards={**made.cards, cut: own})).cards if c.card == cut]
        return list(shown.lines)
    [other] = [str(s.fields["text"]) for s in made.screens if s.kind == "ui-words" and s.id == "state:queued"]
    said = {"trees_left": "About 60 loads of wood left standing near the camp", "queued": other}[word]
    assert told((when, word)) == [*told(), *([said] if when == ALWAYS else [])]


@pytest.fixture(scope="module")
def of_saves(made: Catalogue) -> list[WireStore]:
    """The stores on the wire of eight saves: of seed 6 is the first of them that shows hand_hours."""
    return [s for seed in range(8) for s in wire_view(view(random_save(made, seed, False), made)).stores]


def test_only_what_comes_by_a_claim_has_no_rate_to_write(made: Catalogue, of_saves: list[WireStore]) -> None:
    stores = of_saves
    claims = {s.id.removeprefix("item:") for s in made.screens if s.kind == "ui-words" and s.fields.get("comes_by") == "claim"}
    assert {s.store for s in stores if not s.rated} == claims & {s.store for s in stores} >= {"hand_hours", "cart_days"}
    assert any(s.rated for s in stores)


def test_an_empty_store_says_what_each_taker_would_take_of_it(made: Catalogue) -> None:
    save = fires(made)
    held = replace(save.economy, stores={**save.economy.stores, WOOD: Segment(save.economy.time, 0, 0)})
    [store] = [s for s in wire_view(view(replace(save, economy=held), made)).stores if s.store == WOOD and s.at_place is None]
    assert store.now is not None and store.now.rate == 0
    assert store.wants and all(taker.rate < 0 for taker in store.wants)
    wet = replace(save.economy, stores={**save.economy.stores, WOOD: Segment(save.economy.time, 100 * QUANTITY_SCALE, 0)})
    [full] = [s for s in wire_view(view(replace(save, economy=wet), made)).stores if s.store == WOOD and s.at_place is None]
    assert full.wants == []
