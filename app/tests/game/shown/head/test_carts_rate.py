"""The stores page counts the loads that carts take a day at a time, as a day's share with its own row (667, EN117)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.api.game.convert_ahead import preview
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import BeatId, StateId, StretchId
from ashfall_app.economy.steps import Forecast
from ashfall_app.economy.stores import stocked
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE, RATE_SCALE
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.game.past_opening import past_opening
from tests.story import small
from tests.story.conftest import made

__all__ = ["made"]

A_LOAD = 96 * RATE_SCALE // 24
"""A load a day, as the page writes a rate."""


def sending(made: Catalogue, way: str, has: int) -> Save:
    """The post is held, and its carts have the order `way`."""
    save = past_opening(small.new(made), made)
    states = {"seam": "held", "post_way": "keep", "nicholas_is": "post", "fuel_way": way, "post_short": True, "kept": True}
    story = replace(save.story, opened=save.story.opened | {StretchId("iii-5")},
                    states={**save.story.states, **{StateId(name): value for name, value in states.items()}},
                    seen={**save.story.seen, BeatId("news"): Since(1, 1)})
    economy = stocked(save.economy, made)
    full = Segment(economy.time, has * QUANTITY_SCALE, 0)
    stores = {**economy.stores, StoreId("charcoal"): full, StoreId("peat"): full, StoreId("post_fuel"): full}
    return replace(save, story=story, economy=replace(economy, stores=stores))


def shown(made: Catalogue, save: Save, store: str):
    [found] = [s for s in wire_view(view(save, made)).stores if s.store == store and s.at_place is None]
    assert found.now is not None
    return found


@pytest.mark.parametrize(("way", "store", "loads"), [("one", "charcoal", 1), ("two", "charcoal", 2), ("peat", "peat", 1)])
def test_the_carts_share_is_a_row_and_is_in_the_time_it_is_out(made: Catalogue, way: str, store: str, loads: int) -> None:
    before, after = shown(made, sending(made, "none", 30), store), shown(made, sending(made, way, 30), store)
    assert before.carted == 0 and after.carted == -loads * A_LOAD
    rows = {r.name: r.rate for r in after.sources}
    assert rows["Carts to the post"] == after.carted
    assert after.now is not None and before.now is not None
    assert sum(rows.values()) == after.now.rate + after.carted
    assert after.now.rate == before.now.rate, "the amount moves as it did: a load leaves at once, with its cart"
    assert after.empties_at is not None
    left = (after.empties_at - after.now.since) * -(after.now.rate + after.carted)
    assert left == pytest.approx(30 * QUANTITY_SCALE, rel=0.01)


def test_of_an_empty_store_the_carts_take_no_more_than_comes(made: Catalogue) -> None:
    found = shown(made, sending(made, "one", 0), "charcoal")
    assert found.now is not None and found.carted == -max(0, min(A_LOAD, found.now.rate)) and found.empties_at is None


def test_what_a_change_would_do_is_said_with_the_share_too(made: Catalogue) -> None:
    save = sending(made, "one", 30)
    seen = view(save, made)
    ahead = Forecast(save.economy.time + 3600, (), {StoreId("charcoal"): Fraction(1)}, {}, {}, {})
    [after] = [s for s in preview(seen, ahead, True, (), ()).stores_after if s.store == "charcoal"]
    assert after.rate == RATE_SCALE - A_LOAD and after.fills_at is None
    assert after.empties_at is not None
    assert (after.empties_at - save.economy.time) * -after.rate == pytest.approx(30 * QUANTITY_SCALE, rel=0.01)
