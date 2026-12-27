"""A job that works by itself (design, 676): an old mix loses it as the save is brought up to date, and no list of a rule's offers it."""
from dataclasses import replace

from ashfall_app.economy.state import CardShare, Mix, MixShare
from ashfall_app.game.actions import Refusal, SaveMix, Why
from ashfall_app.game.api import act
from ashfall_app.game.save import decode, encode
from ashfall_app.game.versions import ALONE
from ashfall_app.engine.core.ids import CardId, MixId
from tests.game.opening.player import begun, catalogue

WALL, CUT = CardId("drying_wall"), CardId("cut_wood")


def test_the_save_names_every_job_that_works_by_itself() -> None:
    assert ALONE == {card.id for card in catalogue()[0].cards.values() if card.standing and card.standing.by_itself}


def test_an_old_mix_gives_its_share_to_the_rest_of_it_or_to_idle() -> None:
    first = begun(catalogue()[0]).save
    old = replace(first, economy=replace(first.economy, mixes=(
        Mix(MixId("a"), "", (CardShare(WALL, 4_000), CardShare(CUT, 2_000), MixShare(MixId("b"), 1_000))),
        Mix(MixId("b"), "", (CardShare(WALL, 4_000),)))))
    mixes = decode(encode(old)).economy.mixes
    assert mixes[0].parts == (CardShare(CUT, 4_667), MixShare(MixId("b"), 2_333))
    assert mixes[1].parts == ()


def test_the_game_refuses_to_save_the_mix_as_the_save_had_it() -> None:
    """Why the step is still needed now that the wall is laid a load at a time."""
    made = catalogue()[0]
    first = begun(made).save
    held = (CardShare(WALL, 5_000), CardShare(CUT, 5_000))
    old = decode(encode(replace(first, economy=replace(first.economy, mixes=(Mix(MixId("a"), "A", held),)))))
    said = act(old, made, old.economy.time, SaveMix(MixId("a"), held, "A"), old.actions)
    assert isinstance(said, Refusal) and said.why is Why.GONE
    assert not isinstance(act(old, made, old.economy.time, SaveMix(MixId("a"), old.economy.mixes[0].parts, "A"), old.actions), Refusal)
