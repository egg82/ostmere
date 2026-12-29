"""v-2's reserve is the one before the road's share (ruling 719): {all} always holds {s}. iv-7's own stays the store as it stands."""
import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import SumId
from ashfall_app.design.saying.sums import comes_to
from ashfall_app.economy.saying.numbers import TownNumbers
from tests.economy.towns import facts_of, holding


@pytest.mark.parametrize(("beat", "line", "says"), [("slide", 14, 105), ("slide", 15, 105), ("floor_supper", 6, 90)])
def test_the_reserve_a_line_says(made: Catalogue, beat: str, line: int, says: int) -> None:
    blanks = made.lines[beat][line].blanks
    sum_id: SumId = blanks["all" if "all" in blanks else "m"].sum[0].value
    facts = facts_of(made, {})
    ask = TownNumbers(holding(reserve_oil=90), made, facts)
    assert comes_to(made.sums[sum_id].body, facts, lambda _: ask, lambda _, value: str(value)) == says
