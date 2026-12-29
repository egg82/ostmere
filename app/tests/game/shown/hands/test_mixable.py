"""The page offers a mix what `mixable` says, so it has to say what save_mix would answer: a drying job was offered once, and the first
mix that had it was refused."""
from dataclasses import replace

import pytest

from ashfall_app.design.cards import ByParty
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.stages import mixable
from ashfall_app.economy.state import CardShare
from ashfall_app.engine.core.ids import MixId
from ashfall_app.game.actions import Refusal, SaveMix
from ashfall_app.game.api import act, new_save, view
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.opening.player import begun, catalogue
from tests.game.past_opening import past_opening


@pytest.fixture(scope="session")
def saves() -> tuple[Save, Save]:
    made = catalogue()[0]
    first = begun(made).save
    drying = replace(first, story=replace(first.story, seen={**first.story.seen, "t_first_wood": first.economy.time}))
    return drying, past_opening(new_save(made, 1, 20 * HOUR), made)


def test_a_card_is_mixable_where_a_new_mix_of_it_is_saved(saves: tuple[Save, Save]) -> None:
    made, said = catalogue()[0], set[bool]()
    for save in saves:
        for card in view(save, made).cards:
            if isinstance(made.cards[card.card].doer, ByParty):
                continue
            got = act(save, made, save.economy.time, SaveMix(MixId("m"), (CardShare(card.card, 10_000),), "m"), save.actions)
            assert card.mixable is not isinstance(got, Refusal), card.card
            said.add(card.mixable)
    assert said == {True, False}, "both kinds are among them"


def test_a_job_that_goes_on_by_itself_takes_no_share(saves: tuple[Save, Save]) -> None:
    alone = [card for card in catalogue()[0].cards.values() if card.standing and card.standing.by_itself]
    assert alone and not any(mixable(state_of(saves[0].economy, card.id), card) for card in alone)
