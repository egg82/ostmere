"""What holds a card back and what it pays as it starts: rulings 336, 338 and 339, `heat` and `lands` in format.md, and EN109."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction
from typing import Any

import pytest

from ashfall_app.design.cards import ByCrew, ByParty, Card, Outcome, Setting
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact, Name, Op, Value
from ashfall_app.design.effects import CardTarget, Do, Effect, On, Per, PersonTarget, StoreTarget
from ashfall_app.design.ids import PLAYER, OutcomeId, PersonId, StateId
from ashfall_app.design.parts.walkers import Walkers
from ashfall_app.economy.cards import Wait, send, state_of, waits
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import Finished, Trip
from ashfall_app.economy.steps import LightCame, apply
from ashfall_app.economy.stores import Town
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from tests.economy.small import DAY, HOUR, OPEN, begun, card, line, rate, small, there
from tests.economy.towns import holding

JOB = CardId("job")
A, B = PersonId("a"), PersonId("b")
PARTY = ByParty((Case(ALWAYS, 2),), 1, (A, B), (), ALWAYS, ())
MINE = ByCrew(PersonTarget(PLAYER))
THEIRS = ByCrew(PersonTarget(A))
ROLLS = (Outcome(OutcomeId("one"), ALWAYS, (Case(ALWAYS, Fraction(1)),), {}),)


def job(inputs: Mapping[str, int] | None = None, name: str = "job", **more: Any) -> Card:
    return replace(card(name, inputs), **more)


def ends(loop: Loop, hours: int) -> Finished:
    done = loop.run(loop.economy.time + hours * HOUR)
    assert done is not None
    return done


def why(loop: Loop, made: Card) -> tuple[Wait, ...]:
    return waits(loop.now().town, made)


def eats(name: str, amount: int, when: Condition = ALWAYS, each: bool = True) -> Effect:
    return replace(rate(name, On.NEED, "strips", amount, Per.EACH, when=when), each=(CardTarget(JOB),), walkers=Walkers() if each else None)


WAY = StateId("way")
FAR: Condition = Atom(Fact.STATE, "way", Op.IS, "far")


def way(value: str) -> dict[Name, Value]:
    return {**OPEN, (Fact.STATE, "way"): value}


WALK = job(doer=PARTY, hours_out=(Case(ALWAYS, 12),), stages=2, settings=(Setting(WAY, (Case(ALWAYS, ("near", "far")),)),))
FOOD = (eats("each", 6), eats("more", 3, FAR, each=False))


def test_food_goes_as_they_leave_for_each_of_them_and_once() -> None:
    made = small(*FOOD, cards=(WALK,))
    for people, left, after in (((A,), "near", 14), ((A, B), "near", 8), ((A, B), "far", 5)):
        loop = begun(send(holding(strips=20), JOB, people), made, way(left), out=12)
        assert loop.run(1) is None and there(loop.economy, "strips") == after
        home = begun(loop.economy, made, way("far"), out=12)
        assert [ends(home, 13).stage for _ in range(2)] == [1, 2] and home.run(3 * DAY) is None
        assert there(home.economy, "strips") == after


def test_a_party_that_cant_be_fed_doesnt_go_and_the_card_says_so() -> None:
    made = small(*FOOD, cards=(WALK,))
    loop = begun(send(holding(strips=14), JOB, (A, B)), made, way("far"), out=12)
    assert loop.run(DAY) is None and why(loop, WALK) == (Wait.PILE,)
    assert state_of(loop.economy, JOB).trip is None and there(loop.economy, "strips") == 14
    fewer = begun(send(loop.economy, JOB, (A,)), made, way("far"), out=12)
    assert ends(fewer, 13).trip and there(fewer.economy, "strips") == 5


def test_food_and_price_from_one_store_are_paid_together() -> None:
    walk = replace(WALK, stages=1, inputs=(Case(ALWAYS, {StoreId("strips"): Fraction(10)}),))
    for stock, goes in ((15, False), (16, True)):
        loop = begun(send(holding(strips=stock), JOB, (A,)), small(*FOOD, cards=(walk,)), way("near"), out=12)
        assert loop.run(1) is None
        assert (state_of(loop.economy, JOB).trip is not None) is goes and there(loop.economy, "strips") == (0 if goes else stock)


@pytest.mark.parametrize(("price", "leaves"), ((0, 6), (34, 40)))
def test_a_party_leaves_the_second_its_food_is_there_however_the_time_is_cut(price: int, leaves: int) -> None:
    """The second case's price and food are more than the store holds, so some of it has to come by the pile."""
    walk = replace(WALK, inputs=(Case(ALWAYS, {StoreId("strips"): Fraction(price)}),))
    made = small(*FOOD, cards=(walk, line("dig", {"strips": HOUR})), stores=("strips",))
    for stops in ((600,), range(1, 601)):
        loop = begun(send(holding(), JOB, (A,)), made, way("near"), hands={"dig": 1}, out=12)
        for stop in stops:
            loop.run(stop)
            loop = begun(loop.economy, made, way("near"), hands={"dig": 1}, out=12)
        loop.now()
        trip = state_of(loop.economy, JOB).trip
        assert trip is not None and trip.left_at == leaves


def test_a_rate_that_sets_the_food_stands_in_for_the_price() -> None:
    walk = replace(WALK, stages=1, inputs=(Case(ALWAYS, {StoreId("strips"): Fraction(12)}),))
    none, stew = (replace(eats(n, much, FAR, each=False), op=Do.SET, reaches=(StoreTarget(StoreId(s)),)) for n, much, s in
                  (("none", 0, "strips"), ("stew", 7, "meals")))
    for value, strips, meals in (("near", 8, 20), ("far", 20, 13)):
        loop = begun(send(holding(strips=20, meals=20), JOB, (A,)), small(none, stew, cards=(walk,)), way(value), out=12)
        assert loop.run(1) is None and (there(loop.economy, "strips"), there(loop.economy, "meals")) == (strips, meals)


def test_what_is_lost_by_the_way_goes_as_they_come_home() -> None:
    lost = replace(eats("lost", -2), on=On.STORE, walkers=None)
    loop = begun(send(holding(strips=9), JOB, (A,)), small(lost, cards=(replace(WALK, stages=1),)), way("near"), out=12)
    assert loop.run(HOUR) is None and there(loop.economy, "strips") == 9
    assert ends(loop, 12) and loop.run(13 * HOUR) is None and there(loop.economy, "strips") == 7


def test_what_a_party_takes_along_goes_as_it_leaves_as_far_as_there_is_any_and_stops_nobody() -> None:
    along = replace(eats("along", -2), on=On.STORE, walkers=None, as_they_leave=True)
    for doer, stock, after in ((PARTY, 9, 7), (PARTY, 1, 0), (PARTY, 0, 0)):
        walk = replace(WALK, doer=doer)
        made = small(along, cards=(walk,))
        loop = begun(send(holding(strips=stock), JOB, (A, B)), made, way("near"), out=12)
        assert loop.run(1) is None and there(loop.economy, "strips") == after
        assert [ends(loop, 13).last for _ in range(2)] == [False, True] and loop.run(3 * DAY) is None
        assert there(loop.economy, "strips") == after


def test_what_goes_along_is_read_as_they_leave() -> None:
    along = replace(eats("along", -2, FAR), on=On.STORE, walkers=None, as_they_leave=True)
    made = small(along, cards=(replace(WALK, stages=1),))
    for left, home, after in (("near", "far", 9), ("far", "near", 7)):
        out = begun(send(holding(strips=9), JOB, (A,)), made, way(left), out=12)
        assert out.run(1) is None
        back = begun(out.economy, made, way(home), out=12)
        assert ends(back, 13) and back.run(DAY) is None and there(back.economy, "strips") == after


def test_a_rate_with_a_person_acts_only_on_a_trip_that_person_is_on() -> None:
    """Picked, or gone along. It is the same for what goes with them, for the food, and for what is lost by the way."""
    lost = replace(eats("lost", -2), on=On.STORE, walkers=None, person=B)
    walk = replace(WALK, stages=1)
    for of in (lost, replace(lost, as_they_leave=True), replace(eats("eaten", 2, each=False), person=B)):
        for people, along, after in (((A,), (), 9), ((B,), (), 7), ((A, B), (), 7), ((A,), (B,), 7)):
            def leaves(town: Town, _: Card, people: tuple[PersonId, ...] = people, along: tuple[PersonId, ...] = along) -> Trip | None:
                now = town.economy.time
                return Trip(people, along, now, now, {}) if now == 0 else None
            loop = begun(holding(strips=9), small(of, cards=(walk,)), out=12)
            loop.asks = replace(loop.asks, leaves=leaves)
            assert ends(loop, 13) and loop.run(DAY) is None and there(loop.economy, "strips") == after


def test_a_rate_that_sets_the_food_for_one_person_leaves_the_others_price() -> None:
    walk = replace(WALK, stages=1, inputs=(Case(ALWAYS, {StoreId("strips"): Fraction(12)}),))
    none = replace(eats("none", 0, each=False), op=Do.SET, person=B)
    for who, after in ((A, 8), (B, 20)):
        loop = begun(send(holding(strips=20), JOB, (who,)), small(none, cards=(walk,)), way("near"), out=12)
        assert loop.run(1) is None and there(loop.economy, "strips") == after


def test_a_crew_makes_no_trip_that_anybody_is_on() -> None:
    along = replace(eats("along", -2), on=On.STORE, walkers=None, person=A)
    loop = begun(send(holding(strips=9), JOB, ()), small(along, cards=(job(work_hh=(Case(ALWAYS, Fraction(6)),)),)), hands={"job": 1})
    assert ends(loop, 7) and loop.run(DAY) is None and there(loop.economy, "strips") == 9


def test_a_crew_that_nobody_leaves_with_takes_its_things_at_the_end() -> None:
    along = replace(eats("along", -2), on=On.STORE, walkers=None, as_they_leave=True)
    loop = begun(send(holding(strips=9), JOB, ()), small(along, cards=(job(work_hh=(Case(ALWAYS, Fraction(6)),)),)), hands={"job": 1})
    assert loop.run(HOUR) is None and there(loop.economy, "strips") == 9
    assert ends(loop, 6) and loop.run(DAY) is None and there(loop.economy, "strips") == 7


def test_of_two_builds_on_one_store_the_first_in_order_pays() -> None:
    first, second = (job({"wood": 6}, name, work_hh=(Case(ALWAYS, Fraction(6)),)) for name in ("a", "b"))
    made, both = small(cards=(first, second)), send(send(holding(wood=8), first.id, ()), second.id, ())
    for order, pays in (((first, second), "a"), ((second, first), "b")):
        def turned(_: Town, order: tuple[Card, ...] = order) -> tuple[Card, ...]:
            return order
        loop = begun(both, made, hands={"a": 1, "b": 1}, order=turned)
        assert ends(loop, 7).card == pays and there(loop.economy, "wood") == 2
        assert loop.run(DAY) is None
    story = begun(both, made, hands={"a": 1, "b": 1})
    assert ends(story, 7).card == "a"


def test_a_price_over_the_least_that_is_kept_is_paid_the_second_there_is_enough() -> None:
    least = rate("least", On.FLOOR, "roots", 1, Per.STANDING, Do.SET)
    made = small(least, cards=(job({"roots": 3}), line("dig", {"roots": 3600})), stores=("roots",))
    done = ends(begun(send(holding(), JOB, ()), made, hands={"dig": 1}), 1)
    assert (done.card, done.at) == (JOB, 4)


def test_what_the_player_does_waits_for_the_tap_whatever_it_costs() -> None:
    for made in (job(doer=MINE), job(doer=MINE, stages=2), job(outcomes=ROLLS)):
        catalogue = small(cards=(made,))
        loop = begun(holding(), catalogue)
        assert loop.run(DAY) is None and why(loop, made) == (Wait.TAP,)
        assert ends(begun(send(loop.economy, JOB, ()), catalogue), 1).stage == 1
    assert ends(begun(holding(), small(cards=(job(outcomes=ROLLS, at_once=True, doer=THEIRS),))), 1).at == 0
    assert ends(begun(holding(), small(cards=(job(doer=THEIRS),))), 1).at == 0, "what is left finishes as it opens"


def test_the_three_that_nobody_is_sent_on_finish_as_they_open_in_order() -> None:
    names = ("near_walk", "far_walk", "door_fight")
    loop = begun(holding(), small(cards=tuple(job(name=n, outcomes=ROLLS, at_once=True, doer=THEIRS) for n in names)))
    assert {ends(loop, 1).card for _ in names} == set(names) and loop.economy.time == 0


def lesser(_: Town) -> bool:
    return True


def test_a_smithing_card_doesnt_start_a_stage_on_lesser_heat_and_ends_the_one_under_way() -> None:
    made = job(stages=2, full_heat=True, work_hh=(Case(ALWAYS, Fraction(6)),))
    other = replace(made, id=CardId("other"), full_heat=False)
    catalogue = small(cards=(made, other))
    loop = begun(send(send(holding(), JOB, ()), other.id, ()), catalogue, hands={"job": 1})
    assert loop.run(HOUR) is None
    low = begun(loop.economy, catalogue, hands={"job": 1}, lesser_heat=lesser)
    assert ends(low, 6).stage == 1 and low.run(DAY) is None
    assert why(low, made) == (Wait.HEAT,) and state_of(low.economy, CardId("other")).work


def test_a_card_that_waits_for_light_is_done_once_as_a_visit_after_a_night_opens() -> None:
    for made in (job(at_dawn=True, doer=PARTY, outcomes=ROLLS), job(at_dawn=True, doer=PARTY, stages=None), job(at_dawn=True)):
        catalogue = small(cards=(made,))
        loop = begun(holding(), catalogue)
        assert loop.run(DAY) is None and why(loop, made) == (Wait.LIGHT,)
        lit = begun(apply(loop.economy, catalogue, loop.live, (LightCame(),)).economy, catalogue)
        done = ends(lit, 1)
        assert (done.at, done.last, done.trip) == (DAY, True, None)
        assert lit.run(9 * DAY) is None


def test_a_card_that_isnt_open_at_the_light_waits_for_the_next() -> None:
    made = job(at_dawn=True, when=FAR)
    catalogue = small(cards=(made,))
    loop = begun(holding(), catalogue, way("near"))
    passed = apply(loop.economy, catalogue, loop.live, (LightCame(),)).economy
    assert begun(passed, catalogue, way("far")).run(DAY) is None


def test_a_party_goes_through_every_stage_and_is_free_at_the_last() -> None:
    made = replace(WALK, stages=3, inputs=(Case(ALWAYS, {StoreId("rope"): Fraction(2)}),), brings={StoreId("ore"): Fraction(5)})
    loop = begun(send(holding(rope=5, strips=20), JOB, (A, B)), small(*FOOD, cards=(made,)), way("near"), out=12)
    done = [ends(loop, 13) for _ in range(2)]
    assert [(d.stage, d.last, d.brought) for d in done] == [(1, False, {}), (2, False, {})]
    assert loop.run(4 * DAY) is None and why(loop, made) == (Wait.PILE,)
    state = state_of(loop.economy, JOB)
    assert state.trip and state.trip.people == (A, B) and state.last_trip is None
    stocked = begun(replace(loop.economy, stores={**loop.economy.stores, **holding(4 * DAY, rope=2).stores}), small(*FOOD, cards=(made,)),
                    way("near"), out=12)
    last = ends(stocked, 13)
    assert (last.stage, last.last, last.brought) == (3, True, {StoreId("ore"): units(5)}) and last.trip and last.trip.people == (A, B)
    home = state_of(stocked.economy, JOB)
    assert home.trip is None and home.last_trip and there(stocked.economy, "strips") == 8
