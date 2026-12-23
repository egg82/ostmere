"""EN73, `game:iron_could_make`: the iron that the ore and charcoal in store would make at the forge."""
import pytest

from ashfall_app.design.saying.sums import Answer
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.saying.numbers import TownNumbers
from tests.economy.small import OPEN, line, small
from tests.economy.towns import facts_of, holding

FORGE = small(cards=(line("make_iron", {"iron": 3}, {"ore": 4, "charcoal": 2}),))
"""Four ore and two charcoal to each iron, at three iron a hand-hour."""


def would_make(**stores: int) -> Answer:
    ask = TownNumbers(holding(**stores), FORGE, facts_of(FORGE, OPEN))
    return ask(Ref("game", ("iron_could_make",), "game:iron_could_make"))


@pytest.mark.parametrize(("ore", "charcoal", "iron"), [(40, 100, 10), (400, 8, 4), (43, 100, 10), (3, 100, 0), (100, 0, 0)])
def test_the_iron_is_what_the_shorter_of_the_two_stores_allows_in_whole_iron(ore: int, charcoal: int, iron: int) -> None:
    assert would_make(ore=ore, charcoal=charcoal) == iron
