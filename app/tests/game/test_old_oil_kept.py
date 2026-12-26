"""A town that plays now keeps its old oil as it is loaded, from the jars it has had (757): no save kept the nights burned."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import StateId
from ashfall_app.economy.stores import amount_in, put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import new_save
from ashfall_app.game.joint import settled
from ashfall_app.game.known import Seam
from tests.economy.small import HOUR
from tests.story.conftest import made

__all__ = ["made"]
JARS = StoreId("jars")


def test_an_old_save_gets_its_jars_once(made: Catalogue) -> None:
    save = new_save(made, 7, 20 * HOUR)
    save = replace(save, story=replace(save.story, states={**save.story.states, StateId("jars"): 8}))
    assert JARS not in save.economy.stores
    loaded = settled(save, made, Seam())
    assert amount_in(loaded.economy, JARS) == units(8)
    burned = replace(loaded, economy=replace(loaded.economy, stores={**loaded.economy.stores, JARS: put(units(3), loaded.economy.time)}))
    assert amount_in(settled(burned, made, Seam()).economy, JARS) == units(3)
