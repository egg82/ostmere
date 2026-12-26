"""841: what comes with each load of a card of several loads acts with every load, as the card's own pay does."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER, StateId
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.state import CardShare
from ashfall_app.economy.stores import amount_in, put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Action, RunMix, SaveMix
from ashfall_app.game.api import Done, act, advance, new_save, view
from ashfall_app.game.joint import settled
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from tests.game.past_opening import past_opening

PICK, MIX = CardId("pick_bloom"), MixId("m")
MEALS, CAPS = StoreId("meals"), StoreId("dried_caps")
HOUR = 3600


def picking(made: Catalogue, way: str, meals: int, share: bool = True) -> Save:
    """The real town past the opening, with the mushrooms answered and, with `share`, the player picking."""
    save = past_opening(new_save(made, 7, 6 * HOUR), made)
    states = {**save.story.states, StateId("o_bloom"): "dry", StateId("caps_way"): way}
    story = replace(save.story, states=states, opened=save.story.opened | {made.cards[PICK].stretch})
    stores = {**save.economy.stores, MEALS: put(units(meals), save.economy.time)}
    save = settled(replace(save, story=story, economy=replace(save.economy, stores=stores)), made, Seam())
    actions: tuple[Action, ...] = (SaveMix(MIX, (CardShare(PICK, 10_000),), "Main"), RunMix(PLAYER, MIX))
    for action in actions if share else ():
        got = act(save, made, save.economy.time, action, save.actions)
        assert isinstance(got, Done), got
        save = got.save
    return save


def to_load(save: Save, made: Catalogue, load: int) -> Save:
    """An hour at a time, to the hour in which that many loads are done."""
    for _ in range(24):
        if state_of(save.economy, PICK).stage >= load:
            return save
        save = advance(save, made, save.economy.time + HOUR).save
    raise AssertionError(f"load {load} never came")


def has(save: Save, store: StoreId) -> int:
    return amount_in(save.economy, store)


def holding(save: Save, store: StoreId, n: int) -> Save:
    stores = {**save.economy.stores, store: put(units(n), save.economy.time)}
    return replace(save, economy=replace(save.economy, stores=stores))


def strung(save: Save, made: Catalogue, load: int) -> Save:
    """That load has put its own by. The strings are then taken down, so that the next has room."""
    save = to_load(save, made, load)
    assert (state_of(save.economy, PICK).stage, has(save, CAPS)) == (load, units(30)), load
    return holding(save, CAPS, 0)


@pytest.fixture(scope="module", params=[30, 100_000], ids=["room for more", "over the room"])
def towns(request: pytest.FixtureRequest, made: Catalogue) -> tuple[Save, Save]:
    """One that picks, and one with the same meals where nobody does."""
    return picking(made, "dry", request.param), picking(made, "dry", request.param, share=False)


def test_each_load_is_strung_as_it_comes_and_the_towns_meals_are_left(made: Catalogue, towns: tuple[Save, Save]) -> None:
    save, idle = towns
    for load in (1, 2, 3, 4):
        save = strung(save, made, load)
        idle = advance(idle, made, save.economy.time).save
        assert has(save, MEALS) == has(idle, MEALS), load


def test_a_load_for_the_pot_still_goes_in_it(made: Catalogue) -> None:
    save = to_load(picking(made, "eat", 0), made, 1)
    assert has(save, MEALS) == units(30) and not has(save, CAPS)


def test_the_card_says_what_a_load_will_move(made: Catalogue) -> None:
    for way, said in (("dry", {CAPS: units(30)}), ("eat", {MEALS: units(30)})):
        shown = next(c for c in view(holding(picking(made, way, 40), CAPS, 1), made).cards if c.card == PICK)
        assert dict(shown.makes) == said, way


def test_a_save_in_the_middle_keeps_its_loads_and_strings_the_rest(made: Catalogue) -> None:
    """Two loads done with nothing strung, which is what the old rule left until the card was done."""
    half = to_load(picking(made, "eat", 0), made, 2)
    assert state_of(half.economy, PICK).stage == 2 and not has(half, CAPS)
    story = replace(half.story, states={**half.story.states, StateId("caps_way"): "dry"})
    dry = settled(replace(half, story=story), made, Seam())
    for load in (3, 4):
        dry = strung(dry, made, load)
        assert has(dry, MEALS) <= has(half, MEALS), load
