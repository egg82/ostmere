"""851: the bar of an everyday job goes at the job's own pace, and stands where the store is between two whole ones."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.loads.lying import count_of
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from ashfall_app.game.screen import StoreView, View
from tests.game.test_start_share import later, offered
from tests.story.conftest import made

__all__ = ["made", "offered"]

# cut_wood is in the mix, walk_snares alone moves the meat, nobody works cut_poles, and drying_wall works by itself on what cut_wood brings
CUT, SNARES, POLES, WALL = CardId("cut_wood"), CardId("walk_snares"), CardId("cut_poles"), CardId("drying_wall")


def holding(save: Save, store: str, items: float) -> Save:
    held = {**save.economy.stores, StoreId(store): put(int(items * QUANTITY_SCALE), save.economy.time)}
    return replace(save, economy=replace(save.economy, stores=held))


def row(shown: View, store: str) -> StoreView:
    return next(s for s in shown.stores if s.store == store)


@pytest.fixture(scope="module")
def cutting(offered: Save, made: Catalogue) -> Save:
    """There is room for what the jobs bring and for what the wall dries."""
    return later(holding(holding(holding(offered, "damp_wood", 12.25), "dry_wood", 1.5), "meat", 7.25), made, 1)


@pytest.fixture(scope="module")
def shown(cutting: Save, made: Catalogue) -> View:
    return view(cutting, made)


def loaded(save: Save, made: Catalogue) -> Save:
    """A load of three lies on the wall."""
    economy = save.economy
    lying = {count_of(made.cards[WALL]): Segment(economy.time, 3 * QUANTITY_SCALE, 0)}
    return replace(save, economy=replace(economy, stores={**economy.stores, **lying}))
