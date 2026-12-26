"""The carts robbed on the line, and the fuel carts on the road to the post."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PlaceId
from ashfall_app.economy.state import Load
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import new_save
from ashfall_app.game.save import Save
from tests.economy.saying.asking import asked, said, tallied


def sent(save: Save, *charcoal: int, landed: bool = False) -> Save:
    """A cartload or two on its way to the post, or already there."""
    now = save.economy.time
    loads = tuple(Load(PlaceId("post"), StoreId("post_fuel"), units(n), now - 3600, now if landed else now + 3600) for n in charcoal)
    return replace(save, economy=replace(save.economy, loads=loads))


def test_the_carts_robbed_are_the_tally(made: Catalogue) -> None:
    save = new_save(made, 7, 20 * 3600)
    assert asked(save, made, "carts_robbed") == 0 and said(save, made, "john_asks.3").startswith("None, since")
    assert said(tallied(save, **{"carts:robbed": 2}), made, "john_asks.3").startswith("Two, since")


@pytest.mark.parametrize(("loads", "carts"), [((96,), 1), ((192,), 2), ((150,), 2), ((), 0)])
def test_a_cart_carries_96_and_a_part_load_is_a_cart(made: Catalogue, loads: tuple[int, ...], carts: int) -> None:
    assert asked(sent(new_save(made, 7, 20 * 3600), *loads), made, "fuel_carts_road") == carts


def test_a_cart_that_has_arrived_is_off_the_road(made: Catalogue) -> None:
    save = new_save(made, 7, 20 * 3600)
    assert asked(sent(save, 192, landed=True), made, "fuel_carts_road") == 0
    assert " two carts on the road" in said(sent(save, 192), made, "o_fetch.5")
