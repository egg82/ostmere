"""Stopping anywhere on the way gives the same economy, on the real catalogue, with somebody at work on the first cards."""
import random
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.economy.loop import Asks, Loop
from ashfall_app.economy.measures import check
from ashfall_app.economy.state import Economy
from ashfall_app.economy.stores import Town
from ashfall_app.engine.core.ids import CardId
from tests.economy.towns import facts_of, holding

HOUR = 3600
FACTS: dict[Name, Value] = {
    (Fact.OPENED, "i-1"): True, (Fact.OPENED, "i-2"): True, (Fact.STAGE, "clay_hearth"): 1, (Fact.STAGE, "cook_pot"): 1,
    (Fact.SEEN, "SL11"): True, (Fact.STATE, "season"): "still"}
HANDS = {"cut_wood": Fraction(1, 3), "dig_roots": Fraction(2, 7), "walk_snares": Fraction(1, 5), "cook_pot": Fraction(3, 7),
         "twist_cord": Fraction(5)}


def played(made: Catalogue, stops: list[int]) -> Economy:
    def hands(_: Town) -> dict[CardId, Fraction]:
        return {CardId(card): n for card, n in HANDS.items()}
    economy = holding(1234, dry_wood=9, damp_wood=5, roots=3, meat=1, meals=2)
    for stop in stops:
        loop = Loop(economy, made, facts_of(made, FACTS), Asks(hands))
        assert loop.run(stop) is None
        economy = loop.economy
    return economy


@pytest.mark.parametrize("seed", range(4))
def test_a_span_cut_anywhere_ends_the_same(made: Catalogue, seed: int) -> None:
    rng, end = random.Random(seed), 1234 + 12 * HOUR
    whole = played(made, [end])
    assert whole.pauses and any(name.startswith("full:") for name in whole.tallies)
    assert played(made, [*sorted(rng.sample(range(1235, end), 12)), end]) == whole


def test_every_count_has_a_row_or_an_item_that_owes_it(made: Catalogue) -> None:
    check(made)
