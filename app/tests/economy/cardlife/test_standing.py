"""EN44: the player's rule for who fills a job with one place, and why a job that it can't fill waits."""
from dataclasses import replace
from fractions import Fraction
from typing import Any

import pytest

from ashfall_app.design.cards import Card, Outcome
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Name, Op, Value
from ashfall_app.design.ids import PLAYER, OutcomeId, PersonId
from ashfall_app.economy.cardlife.parties import party_now
from ashfall_app.economy.cardlife.standing import Unfilled
from ashfall_app.economy.cards import send, state_of
from ashfall_app.economy.state import Economy, Me, PartyRule, Pick
from ashfall_app.economy.went import HOME
from ashfall_app.engine.core.ids import CardId
from tests.economy.cardlife.test_parties import NEVER, OTHER, WALK, A, B, C, town, walk
from tests.economy.small import DAY, HOUR, OPEN, small
from tests.economy.towns import holding

RESTED, BEST = PartyRule(Pick.RESTED, None), PartyRule(Pick.BEST, None)

type Went = tuple[CardId, int, tuple[PersonId, ...], int]


def ruled(*rules: PartyRule, home: dict[PersonId, int] | None = None, time: int = 0) -> Economy:
    economy = holding()
    return replace(economy, orders=replace(economy.orders, parties=rules), tallies={HOME + p: at for p, at in (home or {}).items()}, time=economy.time + time)


def job(name: str = "walk", **more: Any) -> Card:
    given: dict[str, Any] = {"slots": 1, "waits": NEVER, **more}
    return walk(name, **given)


def picks(economy: Economy, card: Card, facts: dict[Name, Value] = OPEN) -> tuple[tuple[PersonId, ...], Unfilled | None]:
    now = party_now(town(economy, small(cards=(card, walk("other")), mouths=3), facts).now().town, card)
    return now.people, now.unfilled


def test_the_most_rested_goes_and_nobody_out_yet_is_the_most_rested() -> None:
    assert picks(ruled(RESTED, home={A: 1, B: 5, C: 3}), job()) == ((A,), None)
    assert picks(ruled(RESTED, home={A: 1, C: 3}), job()) == ((B,), None)
    assert picks(ruled(RESTED), job()) == ((A,), None)


def test_the_best_at_it_goes_and_a_tie_goes_to_the_more_rested() -> None:
    went_b = Atom(Fact.SENT, WALK, Op.IS, "m1")
    odds = (Outcome(OutcomeId("good"), ALWAYS, (Case(went_b, Fraction(3, 4)), Case(ALWAYS, Fraction(1, 2))), {}), Outcome(OutcomeId("bad"), ALWAYS, (Case(ALWAYS, Fraction(1, 4)),), {}, harms=True))
    late_b = {A: 1, B: 9, C: 3}
    assert picks(ruled(BEST, home=late_b), job(outcomes=odds)) == ((B,), None)
    assert picks(ruled(RESTED, home=late_b), job(outcomes=odds)) == ((A,), None)
    assert picks(ruled(BEST, home={A: 9, B: 5, C: 3}), job()) == ((C,), None)


@pytest.mark.parametrize("waits, own, goes", [(NEVER, False, True), (ALWAYS, False, False), (ALWAYS, True, True)])
def test_a_card_that_waits_for_the_player_is_filled_by_its_own_rule_alone(waits: object, own: bool, goes: bool) -> None:
    rules = (RESTED, replace(RESTED, card=WALK)) if own else (RESTED,)
    loop = town(ruled(*rules), small(cards=(job(waits=waits),), mouths=3))
    loop.run(HOUR)
    assert bool(state_of(loop.economy, WALK).trip) is goes


def test_a_jobs_own_rule_counts_instead_and_a_pick_comes_before_both() -> None:
    by_hand = PartyRule(Pick.HAND, WALK)
    assert picks(ruled(RESTED, by_hand), job(empty=(C,))) == ((C,), None)
    assert picks(ruled(RESTED), job(empty=(C,))) == ((A,), None)
    assert picks(send(ruled(RESTED), WALK, (B,)), job()) == ((B,), None)
    mine = job()
    mine = replace(mine, doer=replace(mine.doer, come=(PLAYER,)))
    assert picks(ruled(RESTED), mine) == ((), Unfilled.YOU) and picks(send(ruled(RESTED), WALK, (PLAYER,)), mine) == ((PLAYER,), None)
    assert picks(ruled(RESTED), job(slots=2, empty=(C,))) == ((C,), None)


@pytest.mark.parametrize("me, night, goes", [(Me.NEVER, False, False), (Me.DARK, False, True), (Me.DARK, True, False), (Me.ANY, True, True)])
def test_the_player_goes_when_the_rule_lets_them(me: Me, night: bool, goes: bool) -> None:
    economy = ruled(replace(RESTED, me=me))
    economy = replace(economy, dusk=economy.time if night else economy.time + HOUR)
    everybody_else = send(economy, OTHER, (A, B))
    card = job()
    made = small(cards=(walk("other"), replace(card, doer=replace(card.doer, come=(PLAYER,)))), mouths=3)
    now = party_now(town(everybody_else, made).now().town, made.cards[WALK])
    assert (now.people, now.unfilled) == (((PLAYER,), None) if goes else ((), Unfilled.YOU))


def test_whoever_went_last_is_left_out_and_the_job_says_so_when_there_is_nobody_else() -> None:
    alone = job(least=0)
    alone = replace(alone, stages=None, doer=replace(alone.doer, come=(A,)))
    made = small(cards=(alone,), mouths=3)
    for twice in (False, True):
        loop = town(ruled(replace(RESTED, twice=twice)), made)
        while state_of(loop.economy, WALK).last_trip is None:
            loop.run(3 * DAY)
        assert loop.economy.tallies[HOME + A] == DAY
        now = party_now(loop.now().town, alone)
        assert now.unfilled is (Unfilled.LAST if twice else None) and now.goes is not twice


def test_a_job_nobody_can_go_on_says_so_and_goes_by_itself_once_somebody_is_home() -> None:
    card = job()
    card = replace(card, doer=replace(card.doer, come=(A,)))
    made = small(cards=(walk("other", hours=6), card), mouths=3)
    loop = town(send(ruled(RESTED), OTHER, (A,)), made)
    loop.run(HOUR)
    assert party_now(loop.now().town, card).unfilled is Unfilled.NOBODY
    while state_of(loop.economy, WALK).trip is None:
        assert loop.economy.time < DAY
        loop.run(DAY)
    trip = state_of(loop.economy, WALK).trip
    assert trip and trip.people == (A,) and trip.left_at == 6 * HOUR


def test_filled_by_a_rule_the_town_is_the_same_in_one_step_as_in_many() -> None:
    round_ = replace(job(hours=7), stages=None)
    made = small(cards=(round_, replace(job("other", hours=5), stages=None)), mouths=3)

    def played(step: int) -> tuple[Economy, list[Went]]:
        loop = town(ruled(replace(RESTED, twice=True, me=Me.DARK)), made)
        out: list[Went] = []
        for to in range(step, 2 * DAY + 1, step):
            while (done := loop.run(to)) or loop.economy.time < to:
                if done and done.trip:
                    out.append((done.card, done.at, done.trip.people, done.trip.left_at))
        return loop.economy, out

    whole, many = played(2 * DAY), played(HOUR // 2)
    assert whole == many and len(whole[1]) > 10
    assert len({people for _, _, people, _ in whole[1]}) >= 3
