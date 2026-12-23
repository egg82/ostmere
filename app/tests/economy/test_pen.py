"""`pen_unfed`: "sets it at each dawn once the gate is on the pen, and clears it at the next dawn after a day with somebody at the ore"."""
import pytest

from ashfall_app.design.conditions import Fact
from ashfall_app.economy.steps import dawn
from tests.economy.small import OPEN, begun, line, small, went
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


def test_with_no_gate_nothing_is_penned() -> None:
    assert unfed_after("hill", gate=False) == [False]
