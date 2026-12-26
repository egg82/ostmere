"""789: a mix with nothing in it is idle time that somebody chose. Nobody on its day falls back to equal parts of the open jobs."""
from dataclasses import replace

import pytest

from ashfall_app.design.cards import ByCrew, Crew
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import PLAYER, CrewId, PersonId
from ashfall_app.economy.state import Mix
from ashfall_app.engine.core.ids import MixId
from tests.economy.hands.test_own_jobs import CREWS, OTHER, PUPIL, QUARRY, STONE, hands
from tests.economy.small import line

NOTHING = Mix(MixId("nothing"), "", ())
ROUND = replace(line("whittle", {"spoons": 1}), doer=ByCrew(PersonTarget(PUPIL)))


@pytest.mark.parametrize(("on", "crews", "idle"), [(PUPIL, (), (PUPIL,)), (STONE, CREWS, (PUPIL, OTHER)), (PLAYER, (), (PLAYER,))])
def test_an_emptied_day_is_idle(on: PersonId | CrewId, crews: tuple[Crew, ...], idle: tuple[PersonId, ...]) -> None:
    got = hands(ROUND, (NOTHING,), on, crews)
    assert all(not got.get(who) for who in idle), got


def test_their_own_rounds_stay_out_of_an_emptied_day_in_a_crew() -> None:
    """The crew's work isn't their day's to empty; the jobs that are theirs alone are."""
    assert ROUND.id in hands(ROUND, crews=CREWS)[PUPIL]
    assert set(hands(ROUND, (NOTHING,), PUPIL, CREWS)[PUPIL]) == {QUARRY.id}
