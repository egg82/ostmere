"""What build_shelter does to the work of the crew n1 (days/week_one/day_two.toml), on the opening's own records."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import StateId
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import advance
from tests.design.opening.test_opening_is_mains import old
from tests.economy.small import HOUR
from tests.game.opening.player import begun, catalogue

SHELTER, WALK = CardId("build_shelter"), CardId("n1_walk_ridge")
WALKS_OUT = {CardId("walk_out_opening"): CardState(stage=75)}
"""All its stages, so that none of them ends in the five hours: each is one more second to work out."""


@pytest.fixture(scope="module")
def made() -> Catalogue:
    return catalogue()[0]


@pytest.mark.parametrize("built", [False, True])
def test_the_walk_takes_as_long_as_on_main(made: Catalogue, built: bool) -> None:
    cards = {c["id"]: c for c in old("cards")}
    (quick,) = (m["amount_bp"] for m in cards[SHELTER]["finished"]["modifiers"] if m["target"] == "lane")
    takes = cards[WALK]["work_s"] / (Fraction(quick, 10_000) if built else 1)
    assert takes == (4 if built else Fraction(24, 5)) * HOUR
    play = begun(made)
    now, told = play.save.economy, play.save.story
    there = {CardId("take_stock"): CardState(stage=1), **WALKS_OUT, **({SHELTER: CardState(stage=1)} if built else {})}
    play.save = replace(play.save, economy=replace(now, cards={**now.cards, **there}),
                        story=replace(told, states={**told.states, StateId("o_cart_opening"): "she_goes"}))
    came = advance(play.save, made, now.time + 5 * HOUR)
    assert not {done.card for done in came.finished} & WALKS_OUT.keys()
    assert [done.at - now.time for done in came.finished if done.card == WALK] == [takes]
