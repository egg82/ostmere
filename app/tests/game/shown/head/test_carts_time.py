"""A store the carts take of in loads has its time from the loads (707): the first second it really is at nothing."""
from dataclasses import replace


from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.api import visit
from ashfall_app.game.save import Save
from tests.game.shown.head.test_carts_rate import sending, shown
from tests.story.conftest import made

__all__ = ["made"]

DAWN = 86_400
"""The first after the save's own time, when the next cart leaves."""


def left(made: Catalogue, way: str, has: float) -> Save:
    """Today's cart has gone."""
    save = sending(made, way, 0)
    economy = save.economy
    stores = {**economy.stores, **{StoreId(s): replace(economy.stores[StoreId(s)], start_value=int(has * QUANTITY_SCALE))
                                   for s in ("charcoal", "peat")}}
    return replace(save, economy=replace(economy, stores=stores, tallies={**economy.tallies, "post:cart": economy.dusk}))


def test_with_the_carts_stopped_it_is_an_ordinary_store(made: Catalogue) -> None:
    found = shown(made, left(made, "none", 30), "charcoal")
    assert found.carted == 0 and found.empties_at is None


def test_the_game_has_it_at_nothing_then_and_not_before(made: Catalogue) -> None:
    save = left(made, "one", 100)
    when = shown(made, save, "charcoal").empties_at
    assert when == 2 * DAWN
    once = visit(save, made, when - 1, False).save
    assert shown(made, once, "charcoal").empties_at == when
    assert amount_in(once.economy, StoreId("charcoal")) > 0
    assert amount_in(visit(once, made, when, False).save.economy, StoreId("charcoal")) == 0


def test_the_time_is_the_same_however_often_it_was_looked_at_on_the_way(made: Catalogue) -> None:
    often, when = left(made, "one", 100), 2 * DAWN
    for now in range(3600, when, 7 * 3600):
        often = visit(often, made, now, False).save
    often = visit(often, made, when - 1, False).save
    assert shown(made, often, "charcoal").empties_at == when
