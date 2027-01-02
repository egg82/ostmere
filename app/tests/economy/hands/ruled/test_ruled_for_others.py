"""A rule that names a job on anybody's day but the player's: it is worked as a mix of that job alone is, and whoever can't do it goes on
with the mix, as they all do while a store it takes waits to fill, or what it makes has no room. So does a rule on a mix none of whose jobs
can go on (1158)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import Do, Effect, On, Per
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
from tests.economy.hands.queue.test_hands_queue import REST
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

    monkeypatch.setattr(people, "kept_off", hurt)
    for rule in (TapRule(LOW, QUARRY.id), MixRule(LOW, QUARRIES.id)):
        assert on(STONE, rule) == {ANN: {QUARRY.id}, BOB: {CardId("walls")}}


def test_nobody_is_given_a_crews_job() -> None:
    town = played().now().town
    assert lends(town, RulesSet(FIRST, (TapRule(LOW, QUARRY.id),))) and not lends(town, RulesSet(STONE, (TapRule(LOW, QUARRY.id),)))


FORGE, SAW = line("forge", {"rings": 1}, {"nails": 1}), line("saw", {"planks": 1})
MINE = replace(REST, id=CardId("mine"))
FORGES = Mix(MixId("forges"), "", (CardShare(FORGE.id, 5_000), CardShare(MINE.id, 5_000)))
"""The other job in it is the player's own, which nobody else can do."""
EITHER = pytest.mark.parametrize("forges", [TapRule(LOW, FORGE.id), MixRule(LOW, FORGES.id)], ids=["job", "mix"])


def turns(rules: tuple[TapRule | MixRule, ...], stores: dict[str, int], hours: int, *effects: Effect) -> list[tuple[int, CardId]]:
    """What ANN goes on to, and in which fifth of an hour, with BOB beside her."""
    made = replace(small(*effects, cards=(CARVE, FORGE, SAW, MINE), stores=("spoons", "nails", "rings", "planks")), people={who: (Case(ALWAYS, True),) for who in (ANN, BOB)})
    loop = Played(replace(holding(), mixes=(Mix(OWN, "own", (CardShare(CARVE.id, 10_000),)), FORGES), placed=TOWN[0], days={FIRST: Day(OWN, rules)},
                          stores={StoreId(s): put(units(n), 0) for s, n in stores.items()}), made, OPEN, Asks(people.hands_now))
    did = [next(iter(through(loop, n * HOUR // 5 + 1).now().table.each[ANN])) for n in range(hours * 5)]
    return [(n, card) for n, card in enumerate(did) if n == 0 or did[n - 1] != card]


@EITHER
def test_it_passes_on_from_a_store_that_ran_out_until_an_hours_worth_is_there(forges: TapRule | MixRule) -> None:
    """Two forgers take two nails an hour, a leak a quarter, and one comes in: the leak alone would have the store fill after a quarter."""
    for rules, behind in (((forges,), CARVE.id), ((forges, TapRule(LOW, SAW.id)), SAW.id)):
        got = turns(rules, {"nails": 1}, 9, rate("found", On.STORE, "nails", 1), rate("leak", On.STORE, "nails", -Fraction(1, 4)))
        assert got == [(0, FORGE.id), (4, behind), (19, FORGE.id), (28, behind), (43, FORGE.id)]


@EITHER
def test_it_passes_on_from_a_full_store_until_a_whole_thing_has_room(forges: TapRule | MixRule) -> None:
    """Two forgers make two rings an hour where two have room, and one is lost."""
    got = turns((forges,), {"nails": 99, "rings": 0}, 6, rate("room", On.CAP, "rings", 2, Per.STANDING, Do.SET), rate("lost", On.STORE, "rings", -1))
    assert got == [(0, FORGE.id), (10, CARVE.id), (15, FORGE.id), (20, CARVE.id), (25, FORGE.id)]
