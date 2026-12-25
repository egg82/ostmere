"""What the season's bill takes for the guards of the two carts: the answer's own cost, and not that of moving one over, which is free."""
from collections.abc import Mapping

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import BillId, StateId
from ashfall_app.economy.bill.prices import Price, price
from ashfall_app.economy.steps import town
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from tests.economy.towns import facts_of, holding

TURNED: Mapping[Name, Value] = {(Fact.SEEN, "raid_2"): True, (Fact.SEEN, "clear_turn"): True}
DUST = StoreId("dust")


def asked(made: Catalogue, line: str, season: str, food: str, wood: str) -> Price:
    facts: Mapping[Name, Value] = {**TURNED, (Fact.STATE, "season"): season, (Fact.STATE, "guard_food"): food, (Fact.STATE, "guard_wood"): wood}
    return price(town(holding(dust=500), made, facts_of(made, facts)), next(b for b in made.bill if b.id == BillId(line)))


@pytest.mark.parametrize(("season", "alone", "beside"), [("drift", 60, 90), ("clear", 120, 180)])
def test_dust_costs_what_its_answer_says_and_more_beside_one_like_it(made: Catalogue, season: str, alone: int, beside: int) -> None:
    """The one that is paid first counts as alone."""
    assert asked(made, "guard_food", season, "dust", "none").stores == {DUST: units(alone)}
    assert asked(made, "guard_wood", season, "none", "dust").stores == {DUST: units(alone)}
    assert [asked(made, line, season, "dust", "dust").stores for line in ("guard_food", "guard_wood")] == [{DUST: units(alone)}, {DUST: units(beside)}]


@pytest.mark.parametrize("line", ["guard_food", "guard_wood"])
def test_no_guard_is_free(made: Catalogue, line: str) -> None:
    for guard in (v for v in made.states[StateId(line)].values if v != "none"):
        both = {"guard_food": "none", "guard_wood": "none", line: str(guard)}
        got = asked(made, line, "drift", both["guard_food"], both["guard_wood"])
        assert got.stores or got.hours, guard
