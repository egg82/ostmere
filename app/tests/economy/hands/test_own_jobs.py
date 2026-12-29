"""A job with an end that names one person who isn't the player comes first in that person's day until it is done, whatever their
mix or their crew's says, while it can run. One that goes round for ever never comes first."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import ByCrew, Card, Crew, Member
from ashfall_app.design.conditions import ALWAYS, Case, Fact
from ashfall_app.design.effects import CrewTarget, PersonTarget, StateTarget, Who
from ashfall_app.design.ids import PLAYER, CrewId, PersonId, StretchId
from ashfall_app.economy.hands.people import hands_now
from ashfall_app.economy.loop import Asks
from ashfall_app.economy.state import CardShare, Day, Economy, Mix
from ashfall_app.engine.core.ids import CardId, MixId
from tests.economy.skills.test_skills import ASKED, LESSON, lesson, lift
from tests.economy.small import OPEN, Played, card, line, small
from tests.economy.towns import holding

PUPIL, OTHER, STONE = PersonId("nest"), PersonId("piers"), CrewId("stone")
QUARRY = replace(line("ore", {"spoons": 1}), doer=ByCrew(CrewTarget(STONE)))
CARVE = line("carve", {"spoons": 1})
MINE = Mix(MixId("mine"), "mine", (CardShare(CARVE.id, 10_000),))
CREWS = (Crew(STONE, ALWAYS, None, (Member(PersonTarget(PUPIL), ALWAYS), Member(PersonTarget(OTHER), ALWAYS)), None, (), StretchId("i-0")),)


def made(job: Card, crews: tuple[Crew, ...] = CREWS):
    out = small(lift("a"), cards=(job, CARVE, QUARRY), stores=("spoons", "wood"))
    return replace(out, people={p: (Case(ALWAYS, True),) for p in (PUPIL, OTHER)}, crews=crews)


def hands(job: Card, mixes: tuple[Mix, ...] = (), on: PersonId | CrewId | None = None, crews: tuple[Crew, ...] = CREWS,
          named: str = PUPIL) -> Mapping[PersonId, Mapping[CardId, Fraction]]:
    days = {on: Day(mixes[0].id)} if on else {}
    economy: Economy = replace(holding(), mixes=mixes, days=days)
    loop = Played(economy, made(job, crews), {**OPEN, (Fact.STATE, ASKED): named}, Asks(hands_now))
    loop.run(1)
    return loop.now().table.each


def of(who: Who) -> Card:
    return lesson(who)


@pytest.mark.parametrize("who", [StateTarget(ASKED), PersonTarget(PUPIL)])
@pytest.mark.parametrize(("on", "crews"), [(None, ()), (None, CREWS), (PUPIL, ()), (PUPIL, CREWS), (STONE, CREWS)])
def test_it_has_the_pupils_day_first_and_no_one_elses(who: Who, on: PersonId | CrewId | None, crews: tuple[Crew, ...]) -> None:
    got = hands(of(who), (MINE,) if on else (), on, crews)
    assert got[PUPIL] == {LESSON: 1}
    assert LESSON not in got[OTHER] and got[OTHER]


def test_a_mix_that_holds_it_at_a_part_doesnt_hold_it_back() -> None:
    half = Mix(MixId("half"), "half", (CardShare(CardId(LESSON), 5_000), CardShare(CARVE.id, 5_000)))
    assert hands(of(StateTarget(ASKED)), (half,), PUPIL)[PUPIL] == {LESSON: 1}


def test_the_players_own_stays_theirs_to_share_out() -> None:
    assert LESSON not in hands(of(StateTarget(ASKED)), (MINE,), PLAYER, (), PLAYER)[PLAYER]


def test_while_a_store_is_short_they_go_on_with_their_own_day() -> None:
    short = replace(card("smoke", {"wood": 12}), doer=ByCrew(StateTarget(ASKED)), work_hh=(Case(ALWAYS, Fraction(8)),))
    assert hands(short)[PUPIL] == {QUARRY.id: 1}
    assert hands(short, (MINE,), PUPIL, ())[PUPIL] == {CARVE.id: 1}


ROUND = replace(line("tend", {"spoons": 1}), doer=ByCrew(StateTarget(ASKED)))


def test_one_that_goes_round_takes_an_equal_part_with_no_mix_set() -> None:
    assert hands(ROUND)[PUPIL] == {QUARRY.id: Fraction(1, 2), ROUND.id: Fraction(1, 2)}


@pytest.mark.parametrize(("on", "crews"), [(PUPIL, ()), (STONE, CREWS)])
def test_one_that_goes_round_is_a_line_of_a_mix_that_is_set(on: PersonId | CrewId, crews: tuple[Crew, ...]) -> None:
    assert ROUND.id not in hands(ROUND, (MINE,), on, crews)[PUPIL]
    holds = Mix(MixId("both"), "both", (CardShare(ROUND.id, 5_000), CardShare(CARVE.id, 5_000)))
    assert hands(ROUND, (holds,), on, crews)[PUPIL][ROUND.id] == Fraction(1, 2)
