"""A save that holds a card which has left the sheets: it loads and plays on, and the card is in it no more."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.state import CardShare, CardState, Mix
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.api import new_save, visit
from ashfall_app.game.save import decode, encode
from tests.economy.small import HOUR
from tests.story.conftest import made

__all__ = ["made"]
GONE = CardId("cut_stakes")
WOOD = CardId("gather_wood")


def test_a_town_that_cut_stakes_plays_on_without_the_job(made: Catalogue) -> None:
    assert GONE not in made.cards and WOOD in made.cards
    save = new_save(made, 7, 20 * HOUR)
    mix = Mix(MixId("own"), "own", (CardShare(WOOD, 4000), CardShare(GONE, 6000)))
    save = replace(save, economy=replace(save.economy, cards={GONE: CardState(), WOOD: CardState()}, mixes=(mix,)))
    loaded = decode(encode(save))
    assert loaded.economy.cards.keys() == {WOOD}
    assert loaded.economy.mixes[0].parts == (CardShare(WOOD, 10_000),)
    visit(loaded, made, 30 * HOUR, True)
