"""format.md, "Standing cards": a card that takes something slows at a full store of the first thing it makes to what is used, and the
second thing it makes comes at that pace. The pot and its fat at iii-1, by a mix, by a rule and by somebody else's work."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER, BeatId, EffectId, PersonId
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import AmountMark, CardShare, CardState, OnStore, TapRule
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.game.actions import RunMix, SaveMix, SetRules
from ashfall_app.game.api import Done, act, advance, new_save
from ashfall_app.game.joint import working
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.economy.small import HOUR
from tests.game.past_opening import past_opening
from tests.story import small as story
from tests.story.conftest import made

__all__ = ["made"]

OTHER, WOOD, POT = PersonId("lucy"), MixId("wood"), MixId("pot")
LARDER, HOURS, EATEN = 36, 6, Fraction(1, 2)
"""The store's own room, and the two mouths' meals an hour."""
ROOTS_A_HAND_HOUR = 12
WANTED = Fraction(3, 2)
"""The fat an hour that the pot and salve burn."""
KITCHENS = {"cook_pot": (None, 6, "r_pot_yield_plain"), "pot_stew": ("stewpot", Fraction(15, 2), "r_pot_yield_stew")}
"""The pot's card by the kitchen chosen, with the meals of a hand-hour at it and iii-1's rate for its fat."""


@pytest.fixture(scope="module")
def past(made: Catalogue) -> Save:
    over = past_opening(new_save(made, 1, 6 * HOUR), made)
    advance(over, made, over.economy.time)
    """Nothing moves: what the game builds of the sheets once is built here."""
    return over


def full(past: Save, made: Catalogue, card: str) -> Save:
    """iii-1 with a full larder, the pot hung and everybody at the wood."""
    upto = next(s.order for s in made.stretches if s.id == "iii-1")
    kitchen = KITCHENS[card][0]
    save = story.with_states(past, **({"o_kitchen": kitchen} if kitchen else {}))
    save = replace(save, story=replace(save.story, opened=frozenset(s.id for s in made.stretches if s.order <= upto),
                                       seen={**save.story.seen, BeatId("first_shift"): Since(0, 0)}))
    at = save.economy.time
    stores = {StoreId(s): put(n * ONE, at) for s, n in {"meals": LARDER, "roots": 60, "meat": 30, "fat": 50, "dry_wood": 30}.items()}
    cards = {CardId(c): CardState(stage=1) for c in ("hang_pot", "clay_hearth", "cook_pot")}
    save = replace(save, economy=replace(save.economy, stores={**save.economy.stores, **stores}, cards={**save.economy.cards, **cards}))
    save = did(save, made, SaveMix(WOOD, (CardShare(CardId("cut_wood"), 10_000),), "wood"))
    save = did(save, made, SaveMix(POT, (CardShare(CardId(card), 5_000), CardShare(CardId("cut_wood"), 5_000)), "pot"))
    return did(did(save, made, RunMix(PLAYER, WOOD)), made, RunMix(OTHER, WOOD))


def did(save: Save, made: Catalogue, action: SaveMix | RunMix | SetRules) -> Save:
    got = act(save, made, save.economy.time, action, save.actions)
    assert isinstance(got, Done), got
    return got.save


def cooks(save: Save, made: Catalogue, card: str, by: str) -> Save:
    if by == "mix":
        return did(save, made, RunMix(PLAYER, POT))
    if by == "other":
        return did(save, made, RunMix(OTHER, POT))
    mark = AmountMark(LARDER * ONE)
    return did(save, made, SetRules(PLAYER, (TapRule(OnStore(StoreId("meals"), False, mark, mark), CardId(card)),)))


def have(save: Save, store: str) -> Fraction:
    return Fraction(save.economy.stores[StoreId(store)].start_value, ONE)


@pytest.mark.parametrize("card", KITCHENS)
@pytest.mark.parametrize("by", ["mix", "rule", "other"])
def test_at_a_full_larder_the_pot_cooks_what_is_eaten_and_gives_fat_for_that(past: Save, made: Catalogue, card: str, by: str) -> None:
    begun = cooks(full(past, made, card), made, card, by)
    after = advance(begun, made, begun.economy.time + HOURS * HOUR).save
    _, meals, rate = KITCHENS[card]
    fat = made.effects[EffectId(f"iii-1/{rate}")].amount
    assert isinstance(fat, Fraction)
    hours = HOURS * EATEN / meals
    """Hand-hours of cooking that make what is eaten. A rule cooks whole meals, so it is up to one meal behind."""
    slack = 1.0 if by == "rule" else 0.01
    assert LARDER - slack <= have(after, "meals") <= LARDER
    assert 60 - have(after, "roots") == pytest.approx(ROOTS_A_HAND_HOUR * hours, abs=2 * slack)
    assert have(after, "fat") == pytest.approx(50 + fat * hours - WANTED * HOURS, abs=slack)


@pytest.mark.parametrize("card", KITCHENS)
def test_what_the_pot_cant_use_of_its_share_goes_to_the_rest_of_the_mix(past: Save, made: Catalogue, card: str) -> None:
    save = cooks(full(past, made, card), made, card, "mix")
    used = EATEN / KITCHENS[card][1]
    each = Loop(save.economy, made, working(save, made, Seam()).facts).now().table.each
    assert each[PLAYER] == {card: used, "cut_wood": 1 - used}
