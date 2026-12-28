"""What a rate that falls due once does to the town's stores: a gift adds, a start counts only where nothing has been counted, and
what a later item brings leaves them alone until then."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Fact, Join, Name, Value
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


@pytest.mark.parametrize("name", ["iii-9/r_reserve_kept", "iii-9/r_reserve_margin", "iv-7/r_oil_floor", "iv-4/r_lens_crates",
                                  "iv-5/r_oil_start", "iii-9/r_feast_reserve", "iv-7/r_oil_floor_raised"])
def test_the_count_of_another_store_leaves_the_towns_alone(made: Catalogue, name: str) -> None:
    store = store_of(made, name)
    assert there(fallen_due(made, name, **{store: 5}), store) == 5


def test_the_lamps_oil_starts_where_nothing_has_counted_any(made: Catalogue) -> None:
    began = fallen_due(made, "iv-5/r_oil_start")
    assert there(began, "lamp_nights") == 30 and "iv-5/r_oil_start" in began.spent
    assert there(fallen_due(made, "iv-5/r_oil_start", lamp_nights=0), "lamp_nights") == 0


def test_the_sack_leaves_the_towns_meals_once_and_what_it_holds_is_only_shown(made: Catalogue) -> None:
    for meals, left in ((100, 52), (30, 0)):
        assert there(fallen_due(made, "iv-3/r_watch_sack_out", meals=meals), "meals") == left
    assert there(fallen_due(made, "iv-3/r_watch_sack", meals=20), "meals") == 20


def test_nights_of_the_posts_meals_leave_once_and_what_left_comes_back(made: Catalogue) -> None:
    eats, lost = made.effects[EffectId("ii-4/r_post_eats")], made.effects[EffectId("ii-7/r_traces_post")]
    walkers = made.effects[EffectId("ii-4/r_post_eats_walkers")]
    only = replace(made, effects={**{e.id: replace(e, when=ALWAYS) for e in (eats, lost)}, walkers.id: walkers}, cards={}, people={})
    for meals, left in ((150, 90), (30, 0)):
        loop = begun(holding(post_meals=meals), only)
        assert loop.run(HOUR) is None and loop.run(48 * HOUR) is None
        assert there(loop.economy, "post_meals") == left
        ended = {**only.effects, lost.id: replace(lost, when=Join(False, ()))}
        over = begun(loop.economy, replace(only, effects=ended))
        assert over.run(49 * HOUR) is None and there(over.economy, "post_meals") == meals


def test_a_cap_raised_once_stays_up(made: Catalogue) -> None:
    dry = made.effects[EffectId("after-the-ending/r_lead_hall")]
    done: dict[Name, Value] = {(Fact.OPENED, "after-the-ending"): True, (Fact.DONE, "lead_hall"): True}
    only = replace(made, effects={dry.id: dry}, cards={}, people={}, questions={})
    beds = [cap(begun(holding(beds=1), only, facts).now().town, StoreId("beds")) for facts in ({}, done)]
    assert beds[1] - beds[0] == 4 * QUANTITY_SCALE


def test_a_start_acts_once() -> None:
    made = small(rate("start", On.STORE, "fat", 9, Per.ONCE, Do.SET), rate("used", On.NEED, "fat", 1))
    loop = went(begun(holding(), made), 1)
    assert there(loop.economy, "fat") == 8 and there(went(loop, 1).economy, "fat") == 7


@pytest.mark.parametrize(("name", "store"), [("ii-5/r_hair_ward", "wolf_hair"), ("iii-1/r_chitin_pane", "chitin")])
def test_a_rate_that_is_only_shown_takes_nothing(made: Catalogue, name: str, store: str) -> None:
    assert there(fallen_due(made, name, **{store: 20}), store) == 20
