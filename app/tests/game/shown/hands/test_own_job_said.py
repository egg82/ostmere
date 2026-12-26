"""The job that names one person is the one their line on Town names, before the newest of the others, and in a crew with a row
it stands on their own."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import CardTarget, PersonTarget
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.segments import Segment
from tests.game.shown.test_day_small import claim
from tests.game.shown.test_people_listed import ANN, DIG, HEARTH, SAW, crewed, game, listed, met
from tests.game.shown.test_view_small import begun


def test_their_line_names_it_before_a_newer_card_they_have_hands_on() -> None:
    made = crewed(game(DIG, SAW), True)
    own = replace(made.cards[DIG], doer=ByCrew(PersonTarget(ANN)), standing=None, stages=1, work_hh=(Case(ALWAYS, Fraction(20)),))
    takes = replace(claim("a", 10), reaches=(PersonTarget(ANN),), within=(CardTarget(SAW),))
    made = replace(made, cards={**made.cards, DIG: own}, effects={**made.effects, EffectId("a"): takes})
    save = met(begun(made), ANN)
    save = replace(save, economy=replace(save.economy, cards={DIG: CardState(work=Segment(0, 0, 0))}))
    got, there = listed(save, made)
    assert [c.card for c in got.cards].index(SAW) > [c.card for c in got.cards].index(DIG)
    assert (there[ANN].crew, there[ANN].card, there[ANN].doing) == (HEARTH, DIG, "a stranger: name_dig")
