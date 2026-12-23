"""The last row under a store's rate, for what no other row names (ruling 508)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.effects import On
from ashfall_app.engine.core.units import RATE_SCALE
from ashfall_app.game.api import view
from tests.economy.small import line, rate
from tests.game.shown.test_view_small import WOOD, begun, book
from tests.story import small


def rows(*unnamed: str) -> tuple[list[tuple[str | None, int]], int]:
    """The rows of a store that three cards with names make two of an hour each, and a rate with no name each of `unnamed`."""
    made, saws = book(), tuple(line(name, {"wood": 2}) for name in ("saw", "axe", "wedge"))
    made = replace(made, cards={**made.cards, **{c.id: c for c in saws}},
                   lines={**made.lines, **{f"card:{c.id}": (small.line(f"name_{c.id}", f"card:{c.id}"),) for c in saws}},
                   effects={e.id: e for e in (rate(f"r{n}", On.STORE, "wood", by) for n, by in enumerate(unnamed))})
    [store] = [s for s in view(begun(made), made).stores if s.store == WOOD]
    assert store.now is not None
    return list(store.sources), store.now.rate


@pytest.mark.parametrize("by", [1, 2, 500])
def test_the_rest_has_a_row_however_small_and_the_named_rows_keep_their_own(by: int) -> None:
    found, whole = rows(str(Fraction(by, RATE_SCALE)))
    assert dict(found)[None] == by and found[-1][0] is None
    assert found[:-1] == rows()[0] and sum(n for _, n in found) == whole


def test_a_rest_that_comes_to_nothing_has_no_row() -> None:
    assert None not in dict(rows()[0])
    assert None not in dict(rows("1/2", "-1/2")[0])
    assert None not in dict(rows(str(Fraction(1, 9 * RATE_SCALE)))[0]), "less than the page can say"
