"""Somebody on a claim that has a word of its own says that word on the town's list (ruling 702). "At work" is for a claim without one."""
from dataclasses import replace

import pytest

from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import EffectId
from tests.game.shown.test_day_small import claim
from tests.game.shown.test_people_listed import ANN, game, listed, met
from tests.game.shown.test_view_small import begun, word


@pytest.mark.parametrize(("claim_as", "said"), [("claim_x", "a stranger: the claim_x"), (None, "a stranger: at work")])
def test_somebody_on_a_claim_says_its_word(claim_as: str | None, said: str):
    asks = replace(claim("a", 10), reaches=(PersonTarget(ANN),), claim_as=claim_as)
    made = game()
    made = replace(made, effects={**made.effects, EffectId("a"): asks}, screens=(*made.screens, word("claim", "claim_x")))
    _, there = listed(met(begun(made), ANN), made)
    assert there[ANN].doing == said
