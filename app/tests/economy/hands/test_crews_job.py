"""A job has somebody only while the economy gives it all of their hours (781, 807). With a part of them it is a line of their day."""
from collections.abc import Sequence
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import ByCrew, Card, Crew, Member
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import CrewTarget, PersonTarget
from ashfall_app.design.ids import CrewId, PersonId, StretchId
from ashfall_app.economy.cardlife.has_them import jobs_of
from ashfall_app.economy.hands.people import hands_now
from ashfall_app.economy.loop import Asks, Loop
from ashfall_app.economy.state import CardShare, CardState, Day, Economy, Mix, Segment, Trip
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from tests.economy.small import OPEN, Played, card, line, small
from tests.economy.towns import holding

ANN, BOB, CAT, STONE = PersonId("nest"), PersonId("piers"), PersonId("wat"), CrewId("stone")
HOURS = (Case(ALWAYS, Fraction(80)),)
WALLS = replace(card("walls"), doer=ByCrew(CrewTarget(STONE)), work_hh=HOURS)
ALONE = replace(card("patch", {"nails": 5}), doer=ByCrew(PersonTarget(ANN)), work_hh=HOURS)
WALK = replace(card("walk"), doer=ByCrew(None), work_hh=HOURS)
CARVE = line("carve", {"spoons": 1})
QUARRY, SAW = (replace(line(n, {"spoons": 1}), doer=ByCrew(CrewTarget(STONE))) for n in ("ore", "saw"))
UNDER_WAY = CardState(work=Segment(0, 0, 0))


def town(people: Sequence[PersonId], states: dict[CardId, CardState], cards: Sequence[Card] = (WALLS,),
         crews_mix: Sequence[CardShare] = (), size: int | None = None) -> Loop:
    crew = Crew(STONE, ALWAYS, None, tuple(Member(PersonTarget(who), ALWAYS) for who in people), size, (), StretchId("i-0"))
    made = replace(small(cards=(CARVE, *cards), stores=("spoons", "nails")),
                   people={p: (Case(ALWAYS, True),) for p in (ANN, BOB, CAT)}, crews=(crew,))
    mixes = [Mix(MixId("own"), "own", (CardShare(CARVE.id, 10_000),))]
    days: dict[PersonId | CrewId, Day] = {ANN: Day(MixId("own"))}
    if crews_mix:
        mixes.append(Mix(MixId("crews"), "crews", tuple(crews_mix)))
        days[STONE] = Day(MixId("crews"))
    economy: Economy = replace(holding(), mixes=tuple(mixes), days=days, cards=states)
    loop = Played(economy, made, OPEN, Asks(hands_now))
    loop.run(1)
    return loop


def jobs(loop: Loop) -> tuple[CardId | None, tuple[tuple[CardId, Fraction], ...]]:
    at = loop.now()
    got = jobs_of(at.town, at.workers, at.table, ANN)
    return got.whole, got.parts


@pytest.mark.parametrize("size", [1, None])
def test_a_job_that_is_all_of_their_day_has_them(size: int | None) -> None:
    assert jobs(town((ANN,) if size else (ANN, BOB), {WALLS.id: UNDER_WAY}, size=size)) == (WALLS.id, ())


def test_a_crew_of_three_with_two_lines_gives_the_job_a_part() -> None:
    loop = town((ANN, BOB, CAT), {WALLS.id: UNDER_WAY}, (WALLS, QUARRY, SAW))
    assert jobs(loop) == (None, ((WALLS.id, Fraction(1, 3)),))


def test_a_crews_own_mix_sets_the_part_or_leaves_the_job_out() -> None:
    half = (CardShare(WALLS.id, 5_000), CardShare(QUARRY.id, 5_000))
    assert jobs(town((ANN, BOB), {WALLS.id: UNDER_WAY}, (WALLS, QUARRY), half)) == (None, ((WALLS.id, Fraction(1, 2)),))
    assert jobs(town((ANN, BOB), {WALLS.id: UNDER_WAY}, (WALLS, QUARRY), (CardShare(QUARRY.id, 10_000),))) == (None, ())


def test_a_walk_has_all_of_them() -> None:
    out = replace(UNDER_WAY, trip=Trip((ANN,), (), 0, 0, {}))
    assert jobs(town((ANN, BOB), {WALK.id: out}, (WALK, QUARRY))) == (WALK.id, ())


def test_a_job_of_their_own_has_them_only_once_it_can_run() -> None:
    assert jobs(town((BOB,), {ALONE.id: UNDER_WAY}, (ALONE,))) == (ALONE.id, ())
    short = town((BOB,), {}, (ALONE,))
    assert short.economy.stores.get(StoreId("nails")) is None and short.now().table.each[ANN] == {CARVE.id: 1}
    assert jobs(short) == (None, ())


def test_with_no_job_their_mix_has_them() -> None:
    assert jobs(town((ANN,), {WALLS.id: CardState(stage=1)}, size=1)) == (None, ())
