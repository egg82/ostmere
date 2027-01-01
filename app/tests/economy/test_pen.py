"""`pen_unfed`: "sets it at each dawn once the gate is on the pen, and clears it at the next dawn after a day with somebody at the ore"."""
import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Fact
from ashfall_app.design.effects import CardTarget, Do, On, Per
from ashfall_app.design.ids import EffectId
from ashfall_app.engine.core.ids import CardId
from ashfall_app.economy.owners import owing
from ashfall_app.economy.limits.kinds import shares_in
from ashfall_app.economy.plan import plan_of
from ashfall_app.economy.steps import dawn
from tests.economy.small import OPEN, begun, line, rate, small, there, went
from tests.economy.towns import facts_of, holding

MADE = small(cards=(line("mine", {"ore": 6}), line("hill", {"roots": 6})), counts=("pen_unfed",))


def unfed_after(*days: str, gate: bool = True, cut: bool = False) -> list[bool]:
    """Whether they are unfed after each dawn, by what somebody works at in the first hour of the day before it."""
    facts = {**OPEN, (Fact.DONE, "cage_gate"): gate}
    economy, out = holding(), list[bool]()
    for card in days:
        for hours, hands in ((1, {card: 1}), (11 if cut else 23, {}), *(((12, {}),) if cut else ())):
            economy = went(begun(economy, MADE, facts, hands=hands), hours).economy
        economy = dawn(economy, MADE, facts_of(MADE, facts), frozenset(), 1).economy
        out.append("pen_unfed" in economy.tallies)
    return out


@pytest.mark.parametrize("cut", [False, True])
def test_a_day_with_nobody_at_the_ore_leaves_them_unfed_until_a_dawn_after_one_with(cut: bool) -> None:
    assert unfed_after("hill", "mine", "hill", cut=cut) == [True, False, True]


PEN = (CardTarget(CardId("cage_gate")),)
HUNGRY = rate("hungry", On.YIELD, "chitin", "1/2", Per.DAY, Do.TIMES, Atom(Fact.STATE, "pen_unfed"), PEN)
CAGE = small(rate("cage", On.STORE, "chitin", 6, Per.NIGHT, within=PEN), HUNGRY,
             rate("colony", On.STORE, "chitin", 5, Per.NIGHT), rate("web", On.STORE, "silk", 4, Per.NIGHT, within=PEN),
             cards=(line("mine", {"ore": 6}), line("hill", {"roots": 6})), counts=("pen_unfed",))


@pytest.mark.parametrize(("card", "brought"), [("hill", 3), ("mine", 6)])
def test_an_unfed_dawn_brings_that_share_and_a_fed_one_the_whole(card: str, brought: int) -> None:
    """iii-2/r_cage_unfed: "share of the cage's chitin that still comes on a day they aren't fed"."""
    facts = {**OPEN, (Fact.DONE, "cage_gate"): True}
    economy = went(begun(holding(), CAGE, facts, hands={card: 1}), 24).economy
    after = dawn(economy, CAGE, facts_of(CAGE, facts), frozenset(), 1).economy
    assert (there(after, "chitin"), there(after, "silk")) == (brought + 5, 4)


def test_a_yield_by_the_day_with_no_rate_beside_it_is_owed() -> None:
    web = rate("web", On.STORE, "silk", 4, Per.NIGHT, within=PEN)
    assert owing(small(HUNGRY, web)) == {(On.YIELD, "times"): 1}


def test_with_no_gate_nothing_is_penned() -> None:
    assert unfed_after("hill", gate=False) == [False]


def test_the_real_cage_brings_half_on_an_unfed_dawn(made: Catalogue) -> None:
    cage = made.effects[EffectId("iii-2/r_cage_chitin")]
    assert [e.id for e in plan_of(made).scaling if shares_in(e, cage)] == ["iii-2/r_cage_unfed"]
    assert [e.id for e in plan_of(made).scaling if e.on is On.YIELD] == ["ii-2/r_site_patch_share", "ii-6/r_frost_beds", "iii-2/r_cage_unfed", "iii-4/r_quiet_humphrey"]
