"""EN41, EN42, EN43, EN46 and EN106: who goes, who can't and why, and for how long."""
from dataclasses import replace
from fractions import Fraction
from typing import Any

import pytest

from ashfall_app.design.cards import ByParty, Card, Member, Setting
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Name, Not, Op, Value
from ashfall_app.design.effects import CardTarget, Do, Effect, Flow, Meant, On, PersonTarget, Per, StateTarget
from ashfall_app.design.ids import PLAYER, EffectId, PersonId, StateId
from ashfall_app.economy.cardlife.parties import Cant, Why, busy_with, party_now
from ashfall_app.economy.cards import Wait, send, state_of, waits
from ashfall_app.economy.placing.on_crew import in_town
from ashfall_app.economy.loop import NOW
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import dawn
from ashfall_app.economy.stores import mouths
from ashfall_app.engine.core.ids import CardId
from tests.economy.small import DAY, HOUR, OPEN, Played, card, small, through
from tests.economy.towns import facts_of, holding

A, B, C = PersonId("m0"), PersonId("m1"), PersonId("m2")
NEVER = Not(ALWAYS)
WALK, OTHER = CardId("walk"), CardId("other")
POT: dict[Name, Value] = {**OPEN, (Fact.STAGE, "cook_pot"): 1}


def walk(name: str = "walk", hours: int | None = 24, slots: int = 2, least: int = 1, waits: Any = ALWAYS, empty: tuple[PersonId, ...] = (),
         out: tuple[Member, ...] = (), along: tuple[Member, ...] = (), inputs: dict[str, int] | None = None, **more: Any) -> Card:
    doer = ByParty((Case(ALWAYS, slots),), least, (PLAYER, A, B, C), empty, waits, out, along)
    return replace(card(name, inputs), **{"doer": doer, "hours_out": (Case(ALWAYS, hours),) if hours is not None else None,
                                          "work_hh": (Case(ALWAYS, Fraction(12)),), **more})


def town(economy: Economy, made: Catalogue, facts: dict[Name, Value] = OPEN) -> Played:
    return Played(economy, made, facts, NOW)


def sent(made: Catalogue, *people: PersonId, to: CardId = WALK, facts: dict[Name, Value] = OPEN) -> Played:
    return town(send(holding(), to, people), made, facts)


def test_one_person_asked_for_twice_stays_on_the_first_and_the_card_says_where() -> None:
    made = small(cards=(walk(), other := walk("other")), mouths=3)
    loop = town(send(send(holding(), WALK, (A,)), OTHER, (A, B)), made)
    assert loop.run(HOUR) is None
    assert state_of(loop.economy, WALK).trip and not state_of(loop.economy, OTHER).trip
    now = loop.now().town
    assert waits(now, other) == (Wait.PARTY,) and party_now(now, other).missing == (Cant(A, Why.BUSY, WALK),)
    through(loop, DAY + HOUR)
    trip = state_of(loop.economy, OTHER).trip
    assert trip and trip.people == (A, B) and trip.left_at == DAY


def test_somebody_a_setting_names_is_on_the_job() -> None:
    keeps = Setting(StateId("mouth"), (Case(ALWAYS, ("m1", "m2")),))
    made = small(cards=(walk(settings=(keeps,)), walk("other")), mouths=3)
    loop = sent(made, A, facts={**OPEN, (Fact.STATE, "mouth"): "m1"})
    assert loop.run(HOUR) is None and busy_with(loop.economy, made, B) == WALK
    assert B not in in_town(loop.now().town) and C in in_town(loop.now().town)


def test_a_party_one_too_few_waits_and_one_too_many_too() -> None:
    made = small(cards=(only := walk(least=2),), mouths=3)
    for people, goes in (((A,), False), ((A, B), True), ((A, B, C), False)):
        loop = sent(made, *people)
        assert loop.run(HOUR) is None and bool(state_of(loop.economy, WALK).trip) == goes
        assert goes or waits(loop.now().town, only) == (Wait.PARTY,)


def test_who_a_state_or_the_card_leaves_out_cant_go() -> None:
    off = (Member(PersonTarget(A), Atom(Fact.STATE, "tired")), Member(StateTarget(StateId("laid_up")), ALWAYS))
    made = small(cards=(only := walk(out=off),), mouths=2)
    loop = sent(made, C, facts={**OPEN, (Fact.STATE, "tired"): True, (Fact.STATE, "laid_up"): "m1"})
    told = party_now(loop.now().town, only)
    assert set(told.cant) == {Cant(A, Why.LEFT_OUT), Cant(B, Why.LEFT_OUT), Cant(C, Why.GONE)} and not told.goes


def test_a_job_that_waits_stays_put_and_any_other_sends_its_own() -> None:
    kinds = {"put": (ALWAYS, ()), "goes": (NEVER, (A, B)), "until": (Atom(Fact.STATE, "hold"), (A, B))}
    for name, (when, people) in kinds.items():
        made = small(cards=(only := walk(waits=when, empty=(A, B, C)),), mouths=3)
        loop = town(holding(), made)
        assert loop.run(HOUR) is None
        trip = state_of(loop.economy, WALK).trip
        assert (trip.people if trip else ()) == people, name
        held = town(holding(), made, {**OPEN, (Fact.STATE, "hold"): True})
        held.now()
        assert party_now(held.now().town, only).unsent == (name != "goes")


def test_its_own_people_go_past_whoever_cant() -> None:
    made = small(cards=(walk(), walk("other", waits=NEVER, empty=(A, B, C))), mouths=3)
    loop = sent(made, A)
    assert loop.run(HOUR) is None
    trip = state_of(loop.economy, OTHER).trip
    assert trip and trip.people == (B, C)


def test_a_job_under_way_isnt_closed_when_its_condition_ends() -> None:
    made = small(cards=(walk(when=Atom(Fact.STATE, "open")),), mouths=1)
    loop = sent(made, A, facts={**OPEN, (Fact.STATE, "open"): True})
    assert loop.run(HOUR) is None
    done = town(loop.economy, made).run(3 * DAY)
    assert done and done.at == DAY


def test_the_player_who_goes_along_holds_the_job_back() -> None:
    along = (Member(PersonTarget(PLAYER), ALWAYS),)
    made = small(cards=(walk(least=0, along=along), walk("other")), mouths=2)
    alone = sent(made)
    assert alone.run(HOUR) is None
    trip = state_of(alone.economy, WALK).trip
    assert trip and trip.people == () and trip.along == (PLAYER,)
    away = town(send(send(holding(), OTHER, (PLAYER,)), WALK, (A,)), small(cards=(walk("other"), walk(least=0, along=along)), mouths=2))
    assert away.run(HOUR) is None and state_of(away.economy, OTHER).trip and not state_of(away.economy, WALK).trip


def test_a_day_and_a_half_read_each_half_day() -> None:
    made = small(cards=(walk(hours=36, stages=2, needs={2: Atom(Fact.STATE, "ready")}),), mouths=1)
    ready: dict[Name, Value] = {**OPEN, (Fact.STATE, "ready"): True}
    loop, ends = sent(made, A, facts=ready), list[int]()
    for half in range(1, 5):
        while done := loop.run(half * 12 * HOUR):
            ends.append(done.at)
        assert (A in in_town(loop.now().town)) == (half >= 3)
    assert ends == [18 * HOUR, 36 * HOUR]
    held = sent(made, A)
    assert held.run(DAY) and held.run(5 * DAY) is None and A not in in_town(held.now().town), "out while the next stage waits"


def test_three_uneven_stages_come_to_the_whole() -> None:
    made = small(cards=(walk(hours=10, stages=7),), mouths=1)
    loop, last = sent(made, A), 0
    while done := loop.run(DAY):
        last = done.at
    assert last == 10 * HOUR


def longer(name: str, op: Do, amount: Fraction | int, unit: str | None, reaches: Any, each: tuple[Any, ...] = (), per: Per = Per.EACH) -> Effect:
    return Effect(EffectId(name), On.TIME, name, op, Fraction(amount), per, None, (reaches,), when=ALWAYS, each=each, unit=unit)


def test_the_rates_on_a_walks_time_add_to_it() -> None:
    at = CardTarget(WALK)
    for effects, crosses, hours in (
            ((longer("day", Do.ADD, 1, None, Flow.CROSSING, (at,)),), True, 48), ((longer("day", Do.ADD, 1, None, Flow.CROSSING, (at,)),), False, 24),
            ((longer("six", Do.ADD, 6, "hours", at, (at,)),), False, 30), ((longer("part", Do.TIMES, Fraction(3, 4), None, at, per=Per.STANDING),), False, 18),
            ((longer("other", Do.ADD, 6, "hours", at, (CardTarget(OTHER),)),), False, 24),
            ((longer("sunk", Do.ADD, 1, "hours", Flow.CROSSING, (StateTarget(StateId("n")),)),), True, 27)):
        made = small(*effects, cards=(walk(crosses=crosses),), mouths=1)
        done = sent(made, A, facts={**OPEN, (Fact.STATE, "n"): 3}).run(9 * DAY)
        assert done and done.at == hours * HOUR, effects


def test_a_party_out_as_its_pace_changes_keeps_what_it_has_done_and_goes_on_at_the_new_one() -> None:
    slow = Atom(Fact.STATE, "slow")
    half = Effect(EffectId("half"), On.SPEED, "walk", Do.TIMES, Fraction(1, 2), Per.STANDING, None, (CardTarget(WALK),), when=slow)
    made = small(half, cards=(walk(),), mouths=1)
    usual = sent(made, A)
    assert usual.run(6 * HOUR) is None
    slowed = town(usual.economy, made, {**OPEN, (Fact.STATE, "slow"): True})
    assert slowed.run(12 * HOUR) is None and state_of(slowed.economy, WALK).ends == 42 * HOUR
    done = town(slowed.economy, made).run(3 * DAY)
    assert done and done.at == 27 * HOUR


@pytest.mark.parametrize("meant", [Meant.BETWEEN, Meant.FLATS_AGAIN, Meant.LATE])
def test_a_rate_that_says_which_time_it_means_leaves_the_trips_own_hours(meant: Meant) -> None:
    rate = replace(longer("six", Do.ADD, 6, "hours", CardTarget(WALK), (CardTarget(WALK),)), meant=meant)
    done = sent(small(rate, cards=(walk(),), mouths=1), A).run(9 * DAY)
    assert done and done.at == 24 * HOUR


def test_who_takes_food_along_doesnt_eat_from_the_pot() -> None:
    for inputs, left in (({"smoked_strips": 2}, 2), ({"cord": 2}, 3)):
        made = small(cards=(walk(inputs=inputs),), mouths=3)
        loop = town(send(holding(smoked_strips=9, cord=9), WALK, (A,)), made, POT)
        assert loop.run(HOUR) is None and state_of(loop.economy, WALK).trip
        assert mouths(loop.now().town) == left


def test_who_left_is_read_at_once_and_told() -> None:
    gone = Atom(Fact.PARTY, "walk", Op.AT_LEAST, 1)
    made = small(cards=(walk(), walk("other", when=gone, waits=NEVER, empty=(B,))), mouths=2)
    loop = sent(made, A)
    assert loop.run(HOUR) is None and state_of(loop.economy, OTHER).trip
    assert {(Fact.SENT, "walk"), (Fact.PARTY, "walk")} <= set(loop.left)


def played(stops: list[int]) -> Economy:
    made = small(cards=(walk(hours=36, stages=None, inputs={"smoked_strips": 2}), walk("other", hours=20, stages=3, waits=NEVER, empty=(B, C))), mouths=3)
    economy = send(holding(1234, smoked_strips=90), WALK, (A,))
    for stop in sorted({*stops, DAY, 2 * DAY, 3 * DAY}):
        economy = through(town(economy, made, POT), stop).economy
        if stop % DAY == 0:
            economy = dawn(economy, made, facts_of(made, POT), frozenset(), 1).economy
    return economy


def test_a_party_out_over_a_dawn_is_the_same_wherever_the_span_is_cut() -> None:
    end = 3 * DAY + 5 * HOUR
    whole = played([end])
    trip = state_of(whole, WALK).trip
    assert trip and state_of(whole, OTHER).last_trip
    assert played([2000, 9 * HOUR + 7, 21 * HOUR, 30 * HOUR + 1, 47 * HOUR + 59, 2 * DAY + 3, end]) == whole
