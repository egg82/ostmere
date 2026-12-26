"""A job has somebody only while the economy gives it all of their hours (781, 807). With a part of them it is a line of their day."""
from collections.abc import Sequence
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import ByCrew, Card, Crew, Member
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import CrewTarget, Effect, PersonTarget
from ashfall_app.design.ids import CrewId, PersonId, StretchId
from ashfall_app.economy.cardlife.has_them import Jobs, Said, jobs_of, said
from ashfall_app.economy.hands.bar import bar_of
from ashfall_app.economy.hands.mixes import shares_of
from ashfall_app.economy.hands.people import hands_now
from ashfall_app.economy.loop import Asks, Loop
from ashfall_app.economy.state import CardShare, CardState, Day, Economy, Mix, Segment, Trip
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from tests.economy.hands.test_claims import takes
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
         crews_mix: Sequence[CardShare] = (), size: int | None = None, effects: Sequence[Effect] = (), own: MixId | None = MixId("own")) -> Loop:
    crew = Crew(STONE, ALWAYS, None, tuple(Member(PersonTarget(who), ALWAYS) for who in people), size, (), StretchId("i-0"))
    made = replace(small(*effects, cards=(CARVE, *cards), stores=("spoons", "nails")),
                   people={p: (Case(ALWAYS, True),) for p in (ANN, BOB, CAT)}, crews=(crew,))
    mixes = [Mix(MixId("own"), "own", (CardShare(CARVE.id, 10_000),))]
    days: dict[PersonId | CrewId, Day] = {ANN: Day(own)}
    if crews_mix:
        mixes.append(Mix(MixId("crews"), "crews", tuple(crews_mix)))
        days[STONE] = Day(MixId("crews"))
    economy: Economy = replace(holding(), mixes=tuple(mixes), days=days, cards=states)
    loop = Played(economy, made, OPEN, Asks(hands_now))
    loop.run(1)
    return loop


def found(loop: Loop, own: MixId | None = MixId("own")) -> Jobs:
    """Ann's, whose lines, claims, mix and idle time come to the whole day."""
    at = loop.now()
    mix = shares_of(at.town, own)
    got, of = jobs_of(at.town, at.workers, at.table, ANN, mix), bar_of(at.town, at.workers, at.table, ANN)
    assert of is not None
    claimed = sum((n for _, n in claims(got)), Fraction(0))
    assert claimed == sum((c.gets for c in of.claims), Fraction(0))
    if got.whole is not None:
        assert of.lines[got.whole] + claimed == 1
    elif got.crew is not None:
        assert sum((n for _, n in got.parts), Fraction(0)) + claimed + of.idle == 1
    page = said(got, own is not None)
    percents = [n for _, n in page.parts] + [n for _, n in page.claims]
    assert all(n > 0 and n % 100 == 0 for n in percents) and sum(percents) <= 10_000
    # a crew leaves the rest idle; a job that has them has no share on the page
    if page.mix is not None and got.crew is None and got.whole is None:
        assert sum(percents) + page.mix == 10_000
    return got


def claims(got: Jobs) -> list[tuple[str, Fraction]]:
    return [(c.source, c.gets) for c in got.claims]


def jobs(loop: Loop) -> tuple[CardId | None, tuple[tuple[CardId, Fraction], ...]]:
    got = found(loop)
    return got.whole, got.parts


@pytest.mark.parametrize("size", [1, None])
def test_a_job_that_is_all_of_their_day_has_them(size: int | None) -> None:
    got = found(town((ANN,) if size else (ANN, BOB), {WALLS.id: UNDER_WAY}, size=size))
    assert (got.whole, got.parts, got.crew) == (WALLS.id, (), None if size else STONE)


def test_a_crew_of_three_with_two_lines_gives_the_job_a_part() -> None:
    loop = town((ANN, BOB, CAT), {WALLS.id: UNDER_WAY}, (WALLS, QUARRY, SAW))
    third = Fraction(1, 3)
    assert jobs(loop) == (None, ((WALLS.id, third), (QUARRY.id, third), (SAW.id, third)))
    assert found(loop).crew == STONE


def test_a_crews_own_mix_sets_the_part_or_leaves_the_job_out() -> None:
    half = (CardShare(WALLS.id, 5_000), CardShare(QUARRY.id, 5_000))
    assert jobs(town((ANN, BOB), {WALLS.id: UNDER_WAY}, (WALLS, QUARRY), half)) == (None, ((WALLS.id, Fraction(1, 2)), (QUARRY.id, Fraction(1, 2))))
    assert jobs(town((ANN, BOB), {WALLS.id: UNDER_WAY}, (WALLS, QUARRY), (CardShare(QUARRY.id, 10_000),))) == (None, ((QUARRY.id, 1),))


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


def test_claims_and_a_job_that_has_the_rest_are_after_it_with_the_claims_as_lines() -> None:
    got = found(town((ANN,), {WALLS.id: UNDER_WAY}, size=1, effects=(takes("rounds", 18, "percent", PersonTarget(ANN)),)))
    assert (got.whole, got.parts, claims(got)) == (WALLS.id, (), [("rounds", Fraction(18, 100))])


def test_a_job_that_leaves_the_mix_a_tenth_is_a_line() -> None:
    nine = town((ANN,), {WALLS.id: UNDER_WAY}, crews_mix=(CardShare(WALLS.id, 9_000), CardShare(CARVE.id, 1_000)), size=1)
    assert nine.now().table.each[ANN] == {WALLS.id: Fraction(9, 10), CARVE.id: Fraction(1, 10)}
    assert found(nine) == Jobs(None, ((WALLS.id, Fraction(9, 10)),))


def test_what_a_crews_mix_leaves_of_a_job_is_idle_and_no_mix_of_theirs_gets_it() -> None:
    got = found(town((ANN, BOB), {WALLS.id: UNDER_WAY}, crews_mix=(CardShare(WALLS.id, 9_000),)))
    assert (got.whole, got.parts, got.crew) == (None, ((WALLS.id, Fraction(9, 10)),), STONE)


def test_a_crews_lines_have_somebody_with_a_mix_of_their_own_until_they_run_dry() -> None:
    lines = found(town((ANN, BOB, CAT), {}, (QUARRY, SAW)))
    half = Fraction(1, 2)
    assert (lines.whole, lines.parts, lines.crew) == (None, ((QUARRY.id, half), (SAW.id, half)), STONE)
    dry = tuple(replace(line(n, {"spoons": 1}, {"nails": 1}), doer=ByCrew(CrewTarget(STONE))) for n in ("ore", "saw"))
    assert found(town((ANN, BOB, CAT), {}, dry)) == Jobs()


def test_a_crew_of_one_is_not_a_crew_that_has_them() -> None:
    assert found(town((ANN,), {}, (QUARRY,), size=1)).crew is None


def page(loop: Loop, own: MixId | None = MixId("own")) -> tuple[list[int], list[int], int | None]:
    got: Said = said(found(loop, own), own is not None)
    return [n for _, n in got.parts], [n for _, n in got.claims], got.mix


def test_thirds_come_to_the_whole_and_the_mix_that_gets_none_has_nought() -> None:
    assert page(town((ANN, BOB, CAT), {WALLS.id: UNDER_WAY}, (WALLS, QUARRY, SAW))) == ([3_400, 3_300, 3_300], [], 0)


def test_claims_alone_are_lines_and_the_mix_has_the_rest() -> None:
    eighteen = town((ANN,), {WALLS.id: CardState(stage=1)}, size=1, effects=(takes("rounds", 18, "percent", PersonTarget(ANN)),))
    assert claims(found(eighteen)) == [("rounds", Fraction(18, 100))]
    assert page(eighteen) == ([], [1_800], 8_200)


def test_a_mix_that_has_the_whole_day_has_no_number() -> None:
    assert page(town((ANN,), {WALLS.id: CardState(stage=1)}, size=1)) == ([], [], None)


def test_a_job_that_has_them_leaves_the_mix_nought() -> None:
    assert page(town((ANN,), {WALLS.id: UNDER_WAY}, size=1)) == ([], [], 0)


def test_two_jobs_that_only_together_leave_the_mix_nothing_are_two_lines() -> None:
    patch, hoe = (replace(card(n), doer=ByCrew(PersonTarget(ANN)), work_hh=HOURS) for n in ("patch", "hoe"))
    got = town((ANN,), {patch.id: UNDER_WAY, hoe.id: UNDER_WAY}, (patch, hoe), size=1)
    assert found(got).whole is None and page(got) == ([5_000, 5_000], [], 0)


def test_somebody_with_no_mix_in_a_crew_has_its_lines() -> None:
    loop = town((ANN, BOB), {}, (QUARRY, SAW), own=None)
    got = found(loop, None)
    assert got.crew == STONE and [c for c, _ in got.parts] == [QUARRY.id, SAW.id]
    assert page(loop, None) == ([5_000, 5_000], [], None)


def test_somebody_with_no_mix_on_has_the_lines_that_the_sheets_give_them() -> None:
    loop = town((ANN,), {}, (), size=1, own=None)
    at = loop.now()
    assert jobs_of(at.town, at.workers, at.table, ANN, {}).parts == ((CARVE.id, 1),)
