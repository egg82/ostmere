"""Who went to the ridge goes on as `ridge_by` (#949): at the hand-over, and for a save that was handed over before there was one."""
from dataclasses import replace

import pytest

from ashfall_app.design.ids import StateId
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.economy.state import CardState
from ashfall_app.game.joint import settled
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, decode, encode
from tests.game.opening.test_handover import before, flag, made, over, pair, there

ANSWERS = (("base", "you"), ("she_goes", "lucy"))
"""A play of each answer, and who it says went."""
RIDGE = StateId("ridge_by")


def without(save: Save) -> Save:
    """As a save that was handed over before `ridge_by` is read."""
    states = {s: v for s, v in save.story.states.items() if s != RIDGE}
    return decode(encode(replace(save, story=replace(save.story, states=states))))


@pytest.mark.parametrize(("play", "who"), ANSWERS)
def test_the_hand_over_says_who_went(play: str, who: str) -> None:
    assert pair(play)[1].story.states[RIDGE] == who


@pytest.mark.parametrize(("play", "who"), ANSWERS)
def test_a_save_handed_over_before_gets_it_from_its_answer(play: str, who: str) -> None:
    old = without(pair(play)[1])
    assert RIDGE not in old.story.states
    now = settled(old, made(), Seam())
    assert now.story.states[RIDGE] == who and flag(now, "ridge_by") == who
    assert settled(now, made(), Seam()) == now


def test_a_save_not_handed_over_gets_none() -> None:
    assert RIDGE not in settled(before("she_goes"), made(), Seam()).story.states


def test_a_bed_not_finished_goes_back_and_does_not_stand() -> None:
    was = before("base")
    cards = {**was.economy.cards, CardId("raised_bed"): CardState(stage=1)}
    cards.pop(CardId("screen_fire"), None)
    now = over(replace(was, economy=replace(was.economy, cards=cards)))
    assert CardId("raised_bed") not in now.economy.cards
    assert there(now, "damp_wood") - there(was, "damp_wood") == 12 and there(now, "stones") - there(was, "stones") == 6
    assert StoreId("stones") in now.economy.stores


def test_a_finished_bed_stands_and_gives_nothing_back() -> None:
    was = before("base")
    cards = {**was.economy.cards, CardId("raised_bed"): CardState(stage=3)}
    cards.pop(CardId("screen_fire"), None)
    now = over(replace(was, economy=replace(was.economy, cards=cards)))
    assert now.economy.cards[CardId("raised_bed")].stage == 3
    assert (there(now, "damp_wood"), there(now, "stones")) == (there(was, "damp_wood"), there(was, "stones"))
