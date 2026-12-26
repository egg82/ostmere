"""How a card starts afresh, and how one takes over from another: EN50, EN65 and format.md on `again` and `takes_over`."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction
from typing import Any

from ashfall_app.design.cards import Again, ByParty, Card, EachSeason
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Name, Value
from ashfall_app.design.ids import PersonId
from ashfall_app.economy.cards import send, state_of
from ashfall_app.economy.changes import show
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import CardState, Economy, Finished
from ashfall_app.economy.steps import Dawn, Reopen, Step, apply, dawn, run
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from tests.economy.small import DAY, HAND_HOUR, HOUR, OPEN, begun, card, small
from tests.economy.towns import facts_of, holding

JOB, NEW = CardId("job"), CardId("new")
FIT = Atom(Fact.STATE, "fit")
A, B = PersonId("a"), PersonId("b")
PARTY = ByParty((Case(ALWAYS, 2),), 1, (A, B), (), ALWAYS, ())
YES: Mapping[Name, Value] = {**OPEN, (Fact.STATE, "fit"): True}
NO: Mapping[Name, Value] = {**OPEN, (Fact.STATE, "fit"): False}


def job(inputs: Mapping[str, int] | None = None, work: int = 0, name: str = "job", **more: Any) -> Card:
    return replace(card(name, inputs), **{"work_hh": (Case(ALWAYS, Fraction(work)),), **more})


def ends(loop: Loop, hours: int) -> Finished:
    done = loop.run(loop.economy.time + hours * HOUR)
    assert done is not None
    return done


def rest(loop: Loop, to: int) -> Economy:
    """On to `to`, where nothing finishes. A card that starts afresh stops the loop, and it is called again."""
    assert loop.run(to) is None
    while loop.afresh:
        assert loop.run(to) is None
    assert loop.economy.time == to
    return loop.economy


def at_dawn(economy: Economy, card: Card, facts: Mapping[Name, Value], *due: Dawn) -> Step:
    made = small(cards=(card,))
    return dawn(economy, made, facts_of(made, facts), frozenset(due), 1)


HUNT = job(when=FIT, doer=PARTY, hours_out=(Case(ALWAYS, 12),), again=Again.NIGHT)


def test_a_hunt_is_tried_again_after_a_night_and_each_try_is_its_own() -> None:
    economy, made = holding(), small(cards=(HUNT,))
    for tries in range(3):
        loop = begun(send(economy, JOB, (A,)), made, YES, out=12)
        assert ends(loop, 13).last
        done = rest(loop, (tries + 1) * DAY)
        assert (state_of(done, JOB).stage, state_of(done, JOB).turns) == (1, tries), "one try a night"
        after = at_dawn(done, HUNT, YES)
        economy = after.economy
        assert state_of(economy, JOB) == CardState(turns=tries + 1)
        assert {(Fact.STAGE, "job"), (Fact.SENT, "job")} <= after.changed
        assert begun(economy, made, YES, out=12).run(economy.time + HOUR) is None, "nobody goes until somebody is sent"


def test_a_hunt_that_cant_be_tried_is_looked_at_again_at_every_dawn() -> None:
    loop = begun(send(holding(), JOB, (A,)), small(cards=(HUNT,)), YES, out=12)
    assert ends(loop, 13)
    done = rest(loop, DAY)
    still = at_dawn(done, HUNT, NO).economy
    assert state_of(still, JOB).stage == 1 and not at_dawn(done, HUNT, NO).changed
    assert state_of(at_dawn(still, HUNT, YES).economy, JOB).stage == 0


def test_a_hunt_that_is_out_over_a_dawn_is_back_as_soon_as_it_is_home() -> None:
    for facts, stage in ((YES, 0), (NO, 1)):
        made = small(cards=(HUNT,))
        out = begun(send(holding(), JOB, (A,)), made, YES, out=30)
        assert out.run(DAY) is None
        over = at_dawn(out.economy, HUNT, YES).economy
        assert state_of(over, JOB).trip
        home = begun(over, made, facts, out=30)
        assert ends(home, 24).at == 30 * HOUR
        after = run(home.economy, made, facts_of(made, facts), 31 * HOUR, 1)
        assert (state_of(after.economy, JOB).stage, after.stopped) == (stage, stage == 0)


def test_a_condition_brings_a_card_back_each_time_it_comes_to_hold() -> None:
    made = small(cards=(piles := job(work=6, when=FIT, again=FIT),))
    economy = rest(begun(holding(), made, NO), HOUR)
    for tries in range(3):
        loop = begun(send(rest(begun(economy, made, YES), economy.time), JOB, ()), made, YES, {"job": 1})
        assert loop.run(economy.time) is None
        done = ends(loop, 7)
        assert done.last and rest(loop, done.at + DAY) and state_of(loop.economy, JOB).stage == 1, "it has held all along"
        economy = rest(begun(loop.economy, made, NO), loop.economy.time + HOUR)
        back = rest(begun(economy, made, YES), economy.time)
        assert (state_of(back, JOB).stage, state_of(back, JOB).turns) == (0, tries + 1)
        assert state_of(at_dawn(economy, piles, NO, Dawn.TURN).economy, JOB).stage == 1


SEASONS = {**OPEN, (Fact.STATE, "season"): "drift"}


def test_a_season_starts_an_unfinished_card_afresh_with_what_its_stage_was_given() -> None:
    runs = job({"wood": 4}, 6, stages=3, again=EachSeason("drift"))
    made = small(cards=(runs,))
    loop = begun(send(holding(wood=8), JOB, ()), made, hands={"job": 1})
    assert ends(loop, 7).stage == 1 and loop.run(8 * HOUR) is None
    turned = at_dawn(loop.economy, runs, SEASONS, Dawn.TURN).economy
    state = state_of(turned, JOB)
    assert (state.stage, state.work, state.given, dict(state.pile)) == (0, None, 2 * HAND_HOUR, {StoreId("wood"): units(4)})
    again = begun(turned, made, hands={"job": 1})
    first = ends(again, 5)
    assert (first.stage, first.at) == (1, 12 * HOUR), "two of its six hours were done"
    other = {**OPEN, (Fact.STATE, "season"): "still"}
    assert state_of(at_dawn(loop.economy, runs, other, Dawn.TURN).economy, JOB).stage == 1


def test_whoever_is_out_as_the_season_turns_finishes_first() -> None:
    fish = job(stages=1, doer=PARTY, hours_out=(Case(ALWAYS, 30),), again=EachSeason("drift"))
    made = small(cards=(fish,))
    out = begun(send(holding(), JOB, (A,)), made, out=30)
    assert out.run(DAY) is None
    turned = at_dawn(out.economy, fish, SEASONS, Dawn.TURN).economy
    home = begun(turned, made, out=30)
    assert ends(home, 7).at == 30 * HOUR and state_of(home.economy, JOB).stage == 1
    assert state_of(rest(home, 31 * HOUR), JOB) == CardState(turns=1)


def test_a_card_undone_by_a_scene_keeps_only_when_it_was_first_shown() -> None:
    made = small(cards=(job({"wood": 4}, stages=2),))
    loop = begun(send(holding(time=5, wood=4), JOB, ()), made)
    facts = facts_of(made, OPEN)
    shown = show(loop.economy, (JOB,))
    done = begun(shown, made)
    assert ends(done, 1)
    assert state_of(apply(done.economy, made, facts, (Reopen(JOB),)).economy, JOB) == CardState(turns=1, first_shown=5)


def test_a_card_that_takes_over_takes_the_people_at_once() -> None:
    old = job(stages=3, doer=PARTY, hours_out=(Case(ALWAYS, 36),))
    new = job(name="new", when=FIT, doer=PARTY, hours_out=(Case(ALWAYS, 12),), takes_over=((FIT, JOB),))
    made = small(cards=(old, new))
    loop = begun(send(holding(), JOB, (A, B)), made, NO, out=12)
    assert ends(loop, 13).stage == 1 and loop.run(15 * HOUR) is None
    over = begun(loop.economy, made, YES, out=12)
    assert over.run(16 * HOUR) is None and (Fact.SENT, "new") in over.afresh
    older = state_of(over.economy, JOB)
    assert (older.stage, older.trip, older.work) == (1, None, None) and older.last_trip
    done = ends(over, 20)
    assert (done.card, done.at) == (NEW, 27 * HOUR) and done.trip and done.trip.people == (A, B)
    assert begun(send(over.economy, JOB, (A,)), made, YES, out=12).run(9 * DAY) is None, "the older one is closed"
