"""A chapter's share that names `takes_from` comes out of those cards alone and goes back to them (moves.moved_among)."""
from ashfall_app.engine import CardId, CardShare
from tests.daythree.play.moves import moved_among

MIX = [CardShare(CardId("rest"), 1300), CardShare(CardId("scavenge"), 700), CardShare(CardId("hand_on_stone"), 8000)]
AMONG = (CardId("rest"), CardId("scavenge"))


def test_a_share_comes_out_of_the_named_cards_in_proportion_and_leaves_the_rest():
    moved = {c.card: c.share_bp for c in moved_among(MIX, -400, AMONG) or ()}
    assert moved == {"rest": 1040, "scavenge": 560, "hand_on_stone": 8000}


def test_a_share_leaving_goes_back_to_the_named_cards():
    taken = list(moved_among(MIX, -400, AMONG) or ())
    assert list(moved_among(taken, 400, AMONG) or ()) == MIX


def test_named_cards_too_small_or_absent_leave_it_to_the_whole_mix():
    assert moved_among(MIX, -2001, AMONG) is None
    assert moved_among(MIX, -400, (CardId("gather_moss"),)) is None
