"""The lamp over the step burns three hours' fat on the wedding evening, and on any evening when somebody is out (EN123)."""
from collections.abc import Mapping
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Name, Op, Value
from ashfall_app.design.effects import On
from ashfall_app.design.ids import EffectId
from tests.economy.small import OPEN, Played, begun, rate, small, there, went
from tests.economy.test_cards_again import A, JOB, PARTY, job, send
from tests.economy.towns import holding

HUNG: Mapping[Name, Value] = {**OPEN, (Fact.STATE, "lamp_hung"): True}
TOWN = small(rate("iii-9/r_green_lamp", On.STORE, "fat", "-1/4", when=Atom(Fact.STATE, "lamp_hung", Op.TRUE)),
             cards=(job(stages=1, doer=PARTY, hours_out=(Case(ALWAYS, 40),)),))
NIGHT = Fraction(3, 4)
"""Three hours at a quarter."""


def town(out: bool, facts: Mapping[Name, Value] = HUNG) -> Played:
    fat = holding(fat=10)
    return begun(send(fat, JOB, (A,)) if out else fat, TOWN, facts, out=40)


def burned(loop: Played) -> Fraction:
    return 10 - there(loop.economy, "fat")


@pytest.mark.parametrize(("out", "says"), [(False, Fraction(0)), (True, NIGHT)])
def test_it_burns_the_night_that_somebody_is_out(out: bool, says: Fraction) -> None:
    loop = went(town(out), 12)
    assert burned(loop) == 0
    assert burned(went(loop, 12)) == says


def test_the_wedding_evening_burns_with_everybody_in() -> None:
    wedding: Mapping[Name, Value] = {**HUNG, (Fact.DAYS, "wedding"): 0}
    assert burned(went(town(False, wedding), 24)) == NIGHT


def test_no_lamp_no_fat() -> None:
    assert burned(went(town(True, OPEN), 24)) == 0


def test_one_step_is_as_many() -> None:
    steps = town(True)
    for _ in range(24):
        went(steps, 1)
    assert burned(steps) == burned(went(town(True), 24)) == NIGHT


def test_the_sheets_rate_is_the_one(made: Catalogue) -> None:
    assert made.effects[EffectId("iii-9/r_green_lamp")].amount == Fraction(-1, 4)
