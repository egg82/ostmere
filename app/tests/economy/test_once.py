"""What a rate that falls due once does to the town's stores: a gift adds, a start counts only where nothing has been counted, and
what a later item brings leaves them alone until then."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Fact, Name, Value
from ashfall_app.design.effects import Do, On, Per, StoreTarget
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.state import Economy
from ashfall_app.economy.stores import cap
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from tests.economy.small import HOUR, begun, rate, small, there, went
from tests.economy.towns import holding


def fallen_due(made: Catalogue, name: str, **stock: int) -> Economy:
    """An hour of a town with this one real rate, which holds."""
    one = replace(made.effects[EffectId(name)], when=ALWAYS)
    loop = begun(holding(**stock), replace(made, effects={one.id: one}, cards={}, people={}))
    assert loop.run(HOUR) is None
    return loop.economy


def store_of(made: Catalogue, name: str) -> str:
    (store,) = [t.store for t in made.effects[EffectId(name)].reaches if isinstance(t, StoreTarget)]
    return store


@pytest.mark.parametrize("name", ["iii-9/r_reserve_kept", "iii-9/r_reserve_margin", "iii-9/r_reserve_grown", "iv-7/r_oil_floor", "iv-4/r_lens_crates", "iv-5/r_row_jars",
                                  "iv-5/r_oil_start", "iii-9/r_feast_reserve", "iv-7/r_oil_floor_raised"])
def test_the_count_of_another_store_leaves_the_towns_alone(made: Catalogue, name: str) -> None:
    store = store_of(made, name)
    assert there(fallen_due(made, name, **{store: 5}), store) == 5


def test_the_lamps_oil_starts_where_nothing_has_counted_any(made: Catalogue) -> None:
    began = fallen_due(made, "iv-5/r_oil_start")
    assert there(began, "lamp_nights") == 30 and "iv-5/r_oil_start" in began.spent
    assert there(fallen_due(made, "iv-5/r_oil_start", lamp_nights=0), "lamp_nights") == 0


def test_what_is_dug_up_leaves_two_thirds(made: Catalogue) -> None:
    assert there(fallen_due(made, "ii-6/r_dug_cellar", meat=30), "meat") == 20


def test_a_cap_raised_once_stays_up(made: Catalogue) -> None:
    dry = made.effects[EffectId("after-the-ending/r_lead_hall")]
    done: dict[Name, Value] = {(Fact.OPENED, "after-the-ending"): True, (Fact.DONE, "lead_hall"): True}
    only = replace(made, effects={dry.id: dry}, cards={}, people={}, questions={})
    beds = [cap(begun(holding(beds=1), only, facts).now().town, StoreId("beds")) for facts in ({}, done)]
    assert beds[1] - beds[0] == 4 * QUANTITY_SCALE


def test_a_start_and_a_part_act_once() -> None:
    made = small(rate("start", On.STORE, "fat", 9, Per.ONCE, Do.SET), rate("part", On.STORE, "roots", Fraction(1, 3), Per.ONCE, Do.TIMES))
    loop = went(begun(holding(roots=9), made), 1)
    assert (there(loop.economy, "fat"), there(loop.economy, "roots")) == (9, 3)
    assert went(loop, 1).economy.stores[StoreId("roots")].start_value == 3 * QUANTITY_SCALE
