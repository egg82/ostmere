"""A card that passes by itself: "Its `work_hh` is the hours of real time that one stage takes, from when its `when` holds; nobody
works it, no share goes to it, and its stages end like any other card's. Cutting a span anywhere gives the same save." And a card tapped
again: it "starts by a tap, runs for its hours, pays, and waits for the next tap"."""
import random
from dataclasses import replace
from fractions import Fraction
from typing import Any

import pytest

from ashfall_app.design.cards import Again, ByCrew, Card
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact, Name, Op, Value
from ashfall_app.design.effects import On, PersonTarget
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.cards import Wait, is_open, send, state_of, waits
from ashfall_app.economy.hands.people import hands_now
from ashfall_app.economy.loop import Asks
from ashfall_app.economy.stages import OWN_DAYS
from ashfall_app.economy.state import CardShare, Day, Economy, Mix
from ashfall_app.economy.steps import run
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from tests.economy.small import DAY, HOUR, OPEN, Played, begun, card, line, rate, small, there
from tests.economy.towns import facts_of, holding

CLOCK, JOB = CardId("clock"), CardId("job")
LIT: Condition = Atom(Fact.STATE, "lit", Op.IS, "yes")
MINE = ByCrew(PersonTarget(PLAYER))


def lit(value: str) -> dict[Name, Value]:
    return {**OPEN, (Fact.STATE, "lit"): value}


def clock(hours: Fraction | int = 5, **more: Any) -> Card:
    return replace(card("clock"), passes=True, work_hh=(Case(ALWAYS, Fraction(hours)),), **more)


def finishes(loop: Played, to: int) -> list[tuple[str, int, int]]:
    out = list[tuple[str, int, int]]()
    while done := loop.run(to):
        out.append((done.card, done.stage, done.at))
    return out


def test_each_stage_takes_its_hours_with_nobody_there() -> None:
    made = small(cards=(clock(stages=3, brings={StoreId("ash"): Fraction(2)}),), stores=("ash",))
    loop = begun(holding(), made)
    assert finishes(loop, DAY) == [("clock", 1, 5 * HOUR), ("clock", 2, 10 * HOUR), ("clock", 3, 15 * HOUR)]
    assert there(loop.economy, "ash") == 2


def test_a_stage_of_a_few_seconds_ends_on_its_second() -> None:
    loop = begun(holding(7), small(cards=(clock(Fraction(1, 1200), stages=2),)))
    assert finishes(loop, 100) == [("clock", 1, 10), ("clock", 2, 13)]


def test_it_counts_from_when_its_when_holds() -> None:
    made = small(cards=(clock(when=LIT),))
    loop = begun(holding(), made, lit("no"))
    assert finishes(loop, 3 * HOUR) == [] and state_of(loop.economy, CLOCK).work is None
    assert finishes(begun(loop.economy, made, lit("yes")), DAY) == [("clock", 1, 8 * HOUR)]


def test_a_stage_that_has_begun_ends_though_its_when_has_stopped_and_the_next_waits() -> None:
    made = small(cards=(clock(when=LIT, stages=2),))
    loop = begun(holding(), made, lit("yes"))
    assert finishes(loop, HOUR) == []
    assert finishes(begun(loop.economy, made, lit("no")), DAY) == [("clock", 1, 5 * HOUR)]


def test_nobody_works_it_and_no_share_goes_to_it() -> None:
    """The player's mix names both, and a second person has no mix. All their hands are on the line."""
    made = small(cards=(clock(), line("cut", {"wood": 1})), stores=("wood",), mouths=1)
    mix = Mix(MixId("m"), "m", (CardShare(CLOCK, 5_000), CardShare(CardId("cut"), 5_000)))
    town = replace(holding(), mixes=(mix,), days={PLAYER: Day(mix.id)})
    loop = Played(town, made, OPEN, Asks(hands_now))
    assert finishes(loop, 5 * HOUR) == [("clock", 1, 5 * HOUR)]
    assert there(loop.economy, "wood") == 10


def test_a_cut_anywhere_gives_the_same_save() -> None:
    """One of four stages and one that never ends, beside a store that fills."""
    clocks = (clock(Fraction(7, 3), stages=4), replace(clock(Fraction(1, 7), stages=None), id=CardId("ticks")))
    made = small(rate("in", On.STORE, "wood", Fraction(10, 7)), cards=(*clocks, line("cut", {"wood": Fraction(5, 11)})), stores=("wood",))
    facts = facts_of(made, OPEN)

    def played(stops: list[int]) -> Economy:
        economy = holding(1234)
        for stop in stops:
            while (step := run(economy, made, facts, stop, 1)).stopped:
                economy = step.economy
            economy = step.economy
        return economy

    end = 11 * HOUR
    whole = played([end])
    assert state_of(whole, CLOCK).stage == 4 and state_of(whole, CardId("ticks")).stage > 70
    for seed in range(5):
        assert played([*sorted(random.Random(seed).sample(range(1235, end), 40)), end]) == whole


def tapped(card_: Card, economy: Economy | None = None) -> Played:
    made = small(cards=(card_,), stores=("ash", "wood"))
    return begun(send(economy or holding(wood=6), card_.id, ()), made)


def again(**more: Any) -> Card:
    return replace(card("job", {"wood": 3}), stages=None, again=Again.TAP, brings={StoreId("ash"): Fraction(1)}, **more)


OWN = again(doer=MINE, inputs=(Case(ALWAYS, {OWN_DAYS: Fraction(5, 86_400), StoreId("wood"): Fraction(3)}),))
"""Five seconds of all the player's time."""
RACK = again(passes=True, work_hh=(Case(ALWAYS, Fraction(1, 80)),))
"""45 seconds of nobody's."""


@pytest.mark.parametrize(("job", "lasts"), [(OWN, 5), (RACK, 45)])
def test_a_card_tapped_again_runs_once_for_each_tap(job: Card, lasts: int) -> None:
    idle = begun(holding(wood=6), small(cards=(job,), stores=("ash", "wood")))
    assert finishes(idle, HOUR) == [] and waits(idle.now().town, job) == (Wait.TAP,)
    first = tapped(job)
    assert finishes(first, HOUR) == [("job", 1, lasts)]
    assert waits(first.now().town, job) == (Wait.TAP,)
    assert (there(first.economy, "ash"), there(first.economy, "wood")) == (1, 3)
    second = tapped(job, first.economy)
    assert finishes(second, 2 * HOUR) == [("job", 2, HOUR + lasts)]
    assert (there(second.economy, "ash"), there(second.economy, "wood")) == (2, 0)


def test_one_worked_at_the_players_share_waits_for_each_tap_too() -> None:
    job = again(doer=MINE, work_hh=(Case(ALWAYS, Fraction(1)),))
    made = small(cards=(job,), stores=("ash", "wood"))
    loop = begun(send(holding(wood=6), JOB, ()), made, hands={"job": 1})
    assert finishes(loop, 5 * HOUR) == [("job", 1, HOUR)] and waits(loop.now().town, job) == (Wait.TAP,)


@pytest.mark.parametrize("job", [replace(OWN, stages=3), replace(RACK, stages=3)])
def test_with_stages_each_waits_for_a_tap_of_its_own_and_the_last_ends_the_card(job: Card) -> None:
    lasts = 5 if job.doer == MINE else 45
    made = small(cards=(job,), stores=("ash", "wood"))
    economy = holding(wood=12)
    for n in range(1, 4):
        assert waits(begun(economy, made).now().town, job) == (Wait.TAP,)
        loop = tapped(job, economy)
        assert finishes(loop, n * HOUR) == [("job", n, (n - 1) * HOUR + lasts)]
        economy = loop.economy
        assert there(economy, "wood") == 12 - 3 * n and (StoreId("ash") in economy.stores) == (n == 3)
    done = tapped(job, economy)
    assert not is_open(done.now().town, job) and finishes(done, DAY) == []
