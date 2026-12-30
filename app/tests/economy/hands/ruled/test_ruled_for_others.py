"""A rule that names a job on anybody's day but the player's: it is worked as a mix of that job alone is, and whoever can't do it goes on
with the mix, as they all do while a store it takes waits to fill."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import On
from ashfall_app.design.ids import CrewId, PersonId
from ashfall_app.economy.crews_mixes import lends
from ashfall_app.economy.hands import people
from ashfall_app.economy.loop import Asks
from ashfall_app.economy.orders import RulesSet
from ashfall_app.economy.placing.town_mixes import FIRST
from ashfall_app.economy.state import AmountMark, CardShare, Day, Mix, MixRule, OnStore, TapRule
from ashfall_app.economy.stores import Town, put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import units
from tests.economy.placing.test_on_crew import ANN, BOB, CARVE, OWN, QUARRY, STONE, TOWN, played
from tests.economy.small import HOUR, OPEN, Played, line, rate, small, through, went
from tests.economy.towns import holding

LOW = OnStore(StoreId("spoons"), False, AmountMark(10 ** 9), AmountMark(10 ** 9))
QUARRIES, CARVES = Mix(MixId("quarries"), "", (CardShare(QUARRY.id, 10_000),)), CARVE.id


def on(whose: PersonId | CrewId, rule: TapRule | MixRule, active: MixId | None = None, placed: bool = False) -> dict[PersonId, set[CardId]]:
    loop = played(TOWN if placed else ({}, {}))
    economy = replace(loop.economy, mixes=(*loop.economy.mixes, QUARRIES), days={whose: Day(active, (rule,))})
    loop.economy = economy
    each = went(loop, 1).now().table.each
    return {who: {card for card, n in each.get(who, {}).items() if n} for who in (ANN, BOB)}


def test_it_is_as_a_mix_of_that_job_alone() -> None:
    for whose, card, mix, placed in ((FIRST, CARVES, OWN, True), (STONE, QUARRY.id, QUARRIES.id, False)):
        got = on(whose, TapRule(LOW, card), placed=placed)
        assert got == {ANN: {card}, BOB: {card}} == on(whose, MixRule(LOW, mix), placed=placed)


def test_whoever_cant_goes_on_with_the_mix(monkeypatch: pytest.MonkeyPatch) -> None:
    assert on(FIRST, TapRule(LOW, QUARRY.id), OWN, True) == {ANN: {CARVES}, BOB: {CARVES}}

    def hurt(_: Town, who: PersonId) -> set[CardId]:
        return {QUARRY.id} if who == BOB else set()

    monkeypatch.setattr(people, "off_work", hurt)
    assert on(STONE, TapRule(LOW, QUARRY.id)) == {ANN: {QUARRY.id}, BOB: {CardId("walls")}}


def test_nobody_is_given_a_crews_job() -> None:
    town = played().now().town
    assert lends(town, RulesSet(FIRST, (TapRule(LOW, QUARRY.id),))) and not lends(town, RulesSet(STONE, (TapRule(LOW, QUARRY.id),)))


def test_it_passes_on_from_a_store_that_ran_out_until_an_hours_worth_is_there() -> None:
    """Two forgers take two nails an hour, a leak a quarter, and one comes in: the leak alone would have the store fill after a quarter."""
    forge, saw = line("forge", {"rings": 1}, {"nails": 1}), line("saw", {"planks": 1})
    made = replace(small(rate("found", On.STORE, "nails", 1), rate("leak", On.STORE, "nails", -Fraction(1, 4)), cards=(CARVE, forge, saw), stores=("spoons", "nails", "rings", "planks")),
                   people={who: (Case(ALWAYS, True),) for who in (ANN, BOB)})
    for rules, behind in (((TapRule(LOW, forge.id),), CARVE.id), ((TapRule(LOW, forge.id), TapRule(LOW, saw.id)), saw.id)):
        mix = Mix(OWN, "own", (CardShare(CARVE.id, 10_000),))
        loop = Played(replace(holding(), mixes=(mix,), placed=TOWN[0], days={FIRST: Day(OWN, rules)}, stores={StoreId("nails"): put(units(1), 0)}),
                      made, OPEN, Asks(people.hands_now))
        did = [next(iter(through(loop, n * HOUR // 5 + 1).now().table.each[ANN])) for n in range(45)]
        turns = [(n, card) for n, card in enumerate(did) if n == 0 or did[n - 1] != card]
        assert turns == [(0, forge.id), (4, behind), (19, forge.id), (28, behind), (43, forge.id)], "in fifths of an hour"
