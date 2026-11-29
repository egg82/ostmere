"""The wire's held_by (api/contract/cards/offers.txt, "Dilemma holds"): a card an open dilemma holds serves the offer's id, and
serves null before the offer shows and once it is answered."""
from ashfall_app import engine as e
from ashfall_app.api import convert
from ashfall_app.api import models as w
from tests.engine.offers.test_dilemma_holds_impl import D, KEEP, P, world


def _card(save: e.Save, rules: e.Rules) -> w.Card:
    wire = convert.view(save, e.view(save, rules))
    assert w.View.model_validate(wire.model_dump()) == wire
    return next(c for c in wire.cards if c.card == P)


def test_a_held_card_serves_the_offer_it_waits_on():
    rules = world()
    tapped = e.decide(e.new_save(rules), rules, 0, e.TapCard(P))
    assert _card(e.advance(tapped, rules, 5), rules).held_by is None
    held = _card(e.advance(tapped, rules, 5_000), rules)
    assert held.held_by == str(D) and held.blocker is not None


def test_the_answer_serves_null():
    rules = world()
    held = e.advance(e.decide(e.new_save(rules), rules, 0, e.TapCard(P)), rules, 5_000)
    assert _card(e.decide(held, rules, 5_000, e.AnswerOffer(D, KEEP)), rules).held_by is None
