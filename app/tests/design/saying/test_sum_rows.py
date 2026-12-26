"""A row of sums is some blank's (format.md), and a `game:` name of the food is said by one of them."""
import pytest
from test_compile_sheets import raw

from ashfall_app.economy.saying.food_names import FOOD

pytestmark = pytest.mark.usefixtures("made")


def test_every_row_of_sums_is_a_blanks() -> None:
    said: set[str] = {fill["from"] for kind in ("lines", "ui-words") for _, r in raw()[kind]
            for fill in r.get("fills", {}).values() if isinstance(fill, dict) and "from" in fill}
    assert [r["from"] for _, r in raw()["sums"] if r["from"] not in said] == []


def test_every_name_of_the_food_is_said_by_a_sum() -> None:
    sources = str([r["source"] for _, r in raw()["sums"]])
    assert [name for name in FOOD if f"game:{name}" not in sources] == []
