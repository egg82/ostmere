"""Every need's `times` in the sheets multiplies something (795, 796, 800)."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import Do, Effect, On, StoreTarget
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.limits.kinds import CART_DAYS, multiplies, town_stores
from ashfall_app.economy.nights.post import on_the_fire
from ashfall_app.economy.plan import plan_of
from tests.design.design_sheets import compiled


@pytest.fixture(scope="module")
def made() -> Catalogue:
    return compiled()


def acts_on_something(made: Catalogue, rate: Effect) -> bool:
    if rate.cuts:
        named = [made.effects[one] for one in rate.cuts]
        if StoreTarget(CART_DAYS) in rate.reaches:
            return all(e.cart_days for e in named)
        return all(town_stores(e) for e in named)
    return any(multiplies(rate, e, t.store) for e in made.effects.values() if e.on is On.NEED and e.op is not Do.TIMES
               for t in e.reaches if isinstance(t, StoreTarget))


def test_none_multiplies_nothing(made: Catalogue) -> None:
    times = [e for e in made.effects.values() if e.on is On.NEED and e.op is Do.TIMES]
    scaling = plan_of(made).scaling
    post = [e.id for e in scaling if on_the_fire(e)]  # As the plan has it: a rate at a place reaches what is kept there.
    assert post == ["iii-5/r_post_half"]
    named = {e.id for e in scaling}
    assert [e.id for e in times if e.id not in post and not (e.id in named and acts_on_something(made, e))] == []


@pytest.mark.parametrize("name", ["iii-6/r_lamp_glass", "after-the-ending/r_dune_slow_post"])
def test_it_finds_a_rate_that_names_nothing(made: Catalogue, name: str) -> None:
    assert not acts_on_something(made, replace(made.effects[EffectId(name)], cuts=()))
