"""The fat a hand-hour at the pot makes is the picked pot's (iii-1/r_pot_yield_*), played through the game's own actions."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER, BeatId, EffectId, StateId, StretchId
from ashfall_app.economy.state import CardShare, CardState
from ashfall_app.economy.stores import amount_in, put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import RunMix, SaveMix
from ashfall_app.game.api import act, advance, new_save
from ashfall_app.game.api import Done, act, advance, new_save
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.economy.small import HOUR
from tests.game.past_opening import past_opening
from tests.story.conftest import made

__all__ = ["made"]
ROOTS, MEAT, FAT, MEALS = (StoreId(name) for name in ("roots", "meat", "fat", "meals"))


@pytest.fixture(scope="module")
def kitchen(made: Catalogue) -> Save:
    save = past_opening(new_save(made, 1, 6 * HOUR), made)
    now = save.economy.time
    opened = save.story.opened | {StretchId(s) for s in ("i-2", "i-7", "iii-1")}
    story = replace(save.story, opened=opened, seen={**save.story.seen, BeatId("first_shift"): Since(0, 0)})
    stores = {**save.economy.stores, ROOTS: put(units(40), now), MEAT: put(units(10), now), FAT: put(units(20), now), MEALS: put(units(10), now), StoreId("dry_wood"): put(units(30), now)}  # A full larder stops the pot, and a cold town is slowed.
    return replace(save, story=story, economy=replace(save.economy, stores=stores))


def made_in_an_hour(save: Save, made: Catalogue, card: str) -> int:
    """The fat an hour ends with when the player is on `card` for it, over what the same hour ends with when nobody is."""
    def after(on: Save) -> int:
        return amount_in(advance(on, made, save.economy.time + HOUR).save.economy, FAT)
    on = save
    for action in (SaveMix(MixId("m"), (CardShare(CardId(card), 10_000),), "m"), RunMix(PLAYER, MixId("m"))):
        got = act(on, made, on.economy.time, action, on.actions)
        assert isinstance(got, Done), got
        on = got.save
    return after(on) - after(save)


@pytest.mark.parametrize(("picked", "card", "rate"), [
    (None, "cook_pot", "r_pot_yield_plain"), ("renderer", "pot_fat", "r_pot_yield_fat"),
    ("smokehouse", "pot_smoke", "r_pot_yield_smoke"), ("stewpot", "pot_stew", "r_pot_yield_stew")])
def test_a_hand_hour_at_the_picked_pot_makes_its_fat(made: Catalogue, kitchen: Save, picked: str | None, card: str,
                                                     rate: str) -> None:
    states = dict(kitchen.story.states)
    if picked:
        states[StateId("o_kitchen")] = picked
    hung = {CardId("hang_pot"): CardState(stage=1)}
    economy = replace(kitchen.economy, cards={**kitchen.economy.cards, **hung})
    save = replace(kitchen, story=replace(kitchen.story, states=states), economy=economy)
    fat = made.effects[EffectId(f"iii-1/{rate}")].amount
    assert isinstance(fat, Fraction)
    assert made_in_an_hour(save, made, card) == fat * units(1)
