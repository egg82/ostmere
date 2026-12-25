"""A job that works by itself (design, 676): an old mix loses it as the save is brought up to date, and no list of a rule's offers it."""
from dataclasses import replace

from ashfall_app.economy.state import CardShare, Mix, MixShare
from ashfall_app.game.api import view
from ashfall_app.game.save import decode, encode
from ashfall_app.game.versions import ALONE
from ashfall_app.engine.core.ids import CardId, MixId
from tests.economy.small import HOUR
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
