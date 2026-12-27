"""An answer of the opening puts the cards it names at the front of the player's queue (main's design/people/townsfolk.txt, "Queued one-off")."""
from dataclasses import replace


from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import BeatId
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import AnswerId, CardId, OfferId
from ashfall_app.game.actions import GiveAnswer
from ashfall_app.story.state import Since
from tests.game.opening.player import Player, begun

ASKED, WALK, HERS, REST = OfferId("o_cart_opening"), CardId("walk_ridge"), CardId("n1_walk_ridge"), CardId("rest")
DONE = (CardId("search_coat"), CardId("knap_edge"), CardId("take_stock"), CardId("build_shelter"))
SEEN = (BeatId("offer_o_cart"), BeatId("t_tired"), BeatId("t_hungry"))


def asked(made: Catalogue) -> Player:
    """The question on the page, and nothing else set or running."""
    play = begun(made)
    now, told = play.save.economy, play.save.story
    play.save = replace(play.save, economy=replace(now, cards={**now.cards, **{card: CardState(stage=1) for card in DONE}}),
                        story=replace(told, seen={**told.seen, **{beat: Since(0, 1) for beat in SEEN}}))
    for at in (1, 2):  # the scenes that this brings, and then what waits for them to be read
        play.step(at)
    assert ASKED in play.save.story.asked
    return play


def answered(play: Player, answer: str) -> int:
    at = play.save.economy.time
    assert play.do(at, GiveAnswer(ASKED, AnswerId(answer))), play.refused
    return at
