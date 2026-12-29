"""A bar takes the time its work and its hands come to, at whatever second it begins (row 147 of tests/game/opening/plays.jsonl, base:
4 seconds of work at half pace, begun at 459, are done at 467)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import Per
from ashfall_app.design.ids import OPENING
from ashfall_app.economy.cards import send, state_of
from ashfall_app.engine.core.ids import CardId
from tests.economy.hands.test_claims import ME, charged, set_to, takes
from tests.economy.hands.test_claims import town as claimed
from tests.economy.hands.test_hands import town
from tests.economy.needs.test_needs import CAPS, DRAINS, opening
from tests.economy.small import HOUR, OPEN, Played, card, small, through

ROAST = replace(card("roast"), work_hh=(Case(ALWAYS, Fraction(4, HOUR)),), doer=ByCrew(ME), stretch=OPENING)
BEGINS = (0, 1, 2, 3)


def tapped(at: int) -> Played:
    needy, found = opening(), small(*DRAINS, *CAPS, cards=(ROAST,))
    made = replace(found, states={**found.states, **needy.states}, needs=needy.needs)
    loop = through(town(made, facts=OPEN, energy=2, fullness=10, warmth=10), at)
    loop.economy = send(loop.economy, ROAST.id, ())
    return loop


def stage(loop: Played) -> int:
    return state_of(loop.economy, CardId("roast")).stage


@pytest.mark.parametrize("at", BEGINS)
def test_four_seconds_of_work_take_tired_hands_eight(at: int) -> None:
    assert stage(through(tapped(at), at + 7)) == 0
    assert stage(through(tapped(at), at + 8)) == 1


@pytest.mark.parametrize("at", BEGINS)
def test_looking_at_every_second_of_it_makes_it_no_shorter(at: int) -> None:
    loop = tapped(at)
    for to in range(at + 1, at + 8):
        assert stage(through(loop, to)) == 0, to
    assert stage(through(loop, at + 8)) == 1


@pytest.mark.parametrize("at", BEGINS)
def test_six_hours_that_are_owed_take_half_of_the_hands_twelve(at: int) -> None:
    loop = through(set_to(claimed(takes("c", 50, "percent", ME))), at)
    charged(loop, takes("cost", 25, "percent", ME, Per.ONCE))
    assert through(loop, at + 12 * HOUR - 1).economy.claims
    assert not through(loop, at + 12 * HOUR).economy.claims
