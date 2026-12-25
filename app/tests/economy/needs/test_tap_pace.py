"""A card or a line that has the player's hands runs to its end at the pace it began at (main's design/core/core.txt: "A tap on HANDS runs
at the speed it had at its start")."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy.state import AmountMark, Day, OnStore, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.hands.test_hands import town
from tests.economy.needs.test_needs import CAPS, DRAINS, opening
from tests.economy.small import OPEN, Played, line, small, there, through
from tests.economy.towns import holding, units

DIG = replace(line("dig", {"stone": 30}), work_hh=(Case(ALWAYS, Fraction(1, 30)),), stretch=OPENING)
"""A bar of 120 seconds brings one stone."""
RULE = TapRule(OnStore(StoreId("stone"), False, AmountMark(units(0)), AmountMark(units(2))), CardId("dig"))


def made() -> Catalogue:
    needy = opening()
    found = small(*DRAINS, *CAPS, cards=(DIG,))
    return replace(found, states={**found.states, **needy.states}, needs=needy.needs)


def digging(energy: int) -> Played:
    return town(made(), days={PLAYER: Day(None, (RULE,))}, facts=OPEN, energy=energy, fullness=10, warmth=10)


def stones(loop: Played, to: int) -> Fraction:
    return there(through(loop, to).economy, "stone")


def test_a_bar_that_was_begun_rested_keeps_its_pace_and_the_next_is_slow() -> None:
    loop = digging(4)
    assert stones(loop, 120) == 1, "tired from 67 seconds on"
    assert stones(loop, 240) == Fraction(3, 2)


def test_a_bar_that_was_begun_tired_stays_slow_once_rested() -> None:
    loop = through(digging(2), 60)
    stores = holding(energy=10, fullness=10, warmth=10).stores
    loop.economy = replace(loop.economy, stores={**loop.economy.stores, StoreId("energy"): replace(stores[StoreId("energy")], start=60)})
    assert stones(loop, 240) == 1
    assert stones(loop, 360) == 2


@pytest.mark.parametrize("cut", [1, 66, 67, 68, 119, 120, 121, 200])
def test_a_cut_anywhere_gives_the_same_save(cut: int) -> None:
    assert through(through(digging(4), cut), 300).economy == through(digging(4), 300).economy
