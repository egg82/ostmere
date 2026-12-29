"""A scoped store set to none, once, says that nothing comes back from there: the town's own store is left as it is."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.limits.later import LATER
from ashfall_app.economy.owners import lacking
from ashfall_app.economy.plan import plan_of
from tests.economy.small import there
from tests.economy.test_once import fallen_due

NONE_BACK = [("ii-2/r_patch_used", "stones"), ("ii-2/r_fog_food", "smoked_strips")]


@pytest.mark.parametrize(("name", "store"), NONE_BACK)
def test_the_rate_is_done_with_nothing_to_do(made: Catalogue, name: str, store: str) -> None:
    effect = made.effects[EffectId(name)]
    assert effect.id not in LATER and lacking(effect, frozenset()) is None
    assert effect.id not in {e.id for e in (*plan_of(made).at_once, *plan_of(made).owed_once)}


@pytest.mark.parametrize(("name", "store"), NONE_BACK)
@pytest.mark.parametrize("stock", [0, 5, 500])  # 500 is past any room, which a take of nothing must not cut down to it.
def test_the_towns_store_is_left_as_it_is(made: Catalogue, name: str, store: str, stock: int) -> None:
    after = fallen_due(made, name, **{store: stock})
    assert there(after, store) == stock and EffectId(name) not in after.spent


@pytest.mark.parametrize(("name", "store"), NONE_BACK)
def test_one_that_brought_something_back_would_still_be_owed(made: Catalogue, name: str, store: str) -> None:
    assert lacking(replace(made.effects[EffectId(name)], amount=Fraction(3)), frozenset()) == "level"
