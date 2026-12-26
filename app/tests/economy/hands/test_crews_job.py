"""A crew's job that is under way has a person in that crew before their own mix does (781), and `job_of` names it."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import ByCrew, Crew, Member
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import CrewTarget, PersonTarget
from ashfall_app.design.ids import CrewId, PersonId, StretchId
from ashfall_app.economy.cardlife.has_them import job_of
from ashfall_app.economy.hands.people import hands_now
from ashfall_app.economy.loop import Asks, Loop
from ashfall_app.economy.state import CardShare, CardState, Day, Economy, Mix, Segment
from ashfall_app.engine.core.ids import CardId, MixId
from tests.economy.small import OPEN, Played, card, line, small
from tests.economy.towns import holding

ANN, BOB, STONE = PersonId("nest"), PersonId("piers"), CrewId("stone")
WALLS = replace(card("walls"), doer=ByCrew(CrewTarget(STONE)), work_hh=(Case(ALWAYS, Fraction(80)),))
CARVE = line("carve", {"spoons": 1})
QUARRY = replace(line("ore", {"spoons": 1}), doer=ByCrew(CrewTarget(STONE)))
UNDER_WAY = CardState(work=Segment(0, 0, 0))


def town(size: int | None, own: PersonId | CrewId = ANN, state: CardState = UNDER_WAY) -> Loop:
    members = (ANN,) if size == 1 else (ANN, BOB)
    crew = Crew(STONE, ALWAYS, None, tuple(Member(PersonTarget(who), ALWAYS) for who in members), size, (), StretchId("i-0"))
    made = replace(small(cards=(WALLS, CARVE, QUARRY), stores=("spoons",)), people={p: (Case(ALWAYS, True),) for p in (ANN, BOB)}, crews=(crew,))
    mix = Mix(MixId("own"), "own", (CardShare(CARVE.id, 10_000),))
    economy: Economy = replace(holding(), mixes=(mix,), days={own: Day(mix.id)}, cards={WALLS.id: state})
    loop = Played(economy, made, OPEN, Asks(hands_now))
    loop.run(1)
    return loop


def hands(loop: Loop) -> Mapping[CardId, Fraction]:
    return loop.now().table.each[ANN]


@pytest.mark.parametrize("size", [1, None])
def test_their_own_mix_gets_no_hours_while_the_crews_job_has_them(size: int | None) -> None:
    loop = town(size)
    assert hands(loop)[WALLS.id] and CARVE.id not in hands(loop)
    assert job_of(loop.now().town, ANN) == WALLS.id


def test_with_no_job_under_way_their_mix_has_them() -> None:
    loop = town(1, state=CardState(stage=1))
    assert hands(loop) == {CARVE.id: 1}
    assert job_of(loop.now().town, ANN) is None


def test_a_job_that_the_crews_own_mix_leaves_out_doesnt_have_them() -> None:
    loop = town(None, own=STONE)
    assert WALLS.id not in hands(loop)
    assert job_of(loop.now().town, ANN) is None
