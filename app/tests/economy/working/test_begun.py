"""`begun:<job>` (format.md, Conditions; SC81): from the second a job's first stage is paid for and under way, and on when it is done."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Card
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Name, Value
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import StateId
from ashfall_app.design.parse import parse
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.economy.cards import send
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import run
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.known import FromEconomy
from tests.economy.small import HOUR, OPEN, begun, card, small, through
from tests.economy.towns import facts_of, holding

JOB = CardId("job")
BEGUN: Name = (Fact.BEGUN, "job")
UNDER = StateId("under_way")
JOB_CARD: Card = replace(card("job", {"dry_wood": 2}), stages=2, work_hh=(Case(ALWAYS, Fraction(2)),))
RULED = StateDef(UNDER, StateKind.FLAG, (), None, (Case(parse("begun:job"), True), Case(ALWAYS, False)))
MADE = replace(small(cards=(JOB_CARD,)), states={UNDER: RULED}, awaited=frozenset({JOB}))
FACTS: Mapping[Name, Value] = {**OPEN, BEGUN: False}


def known(economy: Economy) -> Value | frozenset[str]:
    return FromEconomy(economy, MADE).value(BEGUN)


def test_the_word_is_read_as_a_condition() -> None:
    assert parse("begun:job") == Atom(Fact.BEGUN, "job")


def test_a_job_that_waits_for_its_price_is_not_begun_though_it_was_tapped() -> None:
    loop = begun(send(holding(dry_wood=1), JOB, ()), MADE, FACTS, {"job": 1})
    through(loop, HOUR)
    assert known(loop.economy) is False and loop.live.value((Fact.STATE, "under_way")) is False


@pytest.mark.parametrize("steps", [1, 30])
def test_it_is_begun_as_its_price_is_paid_and_stays_so_when_it_is_done(steps: int) -> None:
    loop = begun(send(holding(dry_wood=4), JOB, ()), MADE, FACTS, {"job": 1})
    loop.now()
    assert known(loop.economy) is False
    for step in range(1, steps + 1):
        while loop.run(step * 8 * HOUR // steps) is not None:
            pass
        assert known(loop.economy) is True, step
        assert loop.live.value((Fact.STATE, "under_way")) is True, step
    assert FromEconomy(loop.economy, MADE).value((Fact.DONE, "job")) is True


def test_a_start_is_told_to_whoever_keeps_the_answers() -> None:
    economy = send(holding(dry_wood=2), JOB, ())
    step = run(economy, MADE, facts_of(MADE, FACTS), HOUR // 2, 1, watched=frozenset())
    assert BEGUN in step.changed and step.stopped


def test_a_change_to_the_stage_forgets_what_was_read_of_the_start() -> None:
    told: dict[Name, Value] = {BEGUN: False}
    facts: KeptFacts = facts_of(MADE, told)
    assert facts.value((Fact.STATE, "under_way")) is False
    told[BEGUN] = True
    facts.changed((Fact.STAGE, "job"))
    assert facts.value((Fact.STATE, "under_way")) is True
