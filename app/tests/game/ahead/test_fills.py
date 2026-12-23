"""When a store that has room is full."""
from dataclasses import replace

from ashfall_app.design.effects import Do, On, Per
from ashfall_app.economy.steps import Forecast
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.game.api import advance, forecast
from tests.economy.small import DAY, HOUR, rate
from tests.game.joined import book, start


def test_a_store_fills_when_it_says_and_one_that_is_full_already_says_nothing() -> None:
    """Room for ten at one an hour, and nothing that takes any."""
    made = book()
    cap = rate("room", On.CAP, "fat", 10, Per.STANDING, Do.SET)
    drip = rate("drip", On.STORE, "fat", 1)
    made = replace(made, effects={**made.effects, cap.id: cap, drip.id: drip})
    fat = StoreId("fat")
    got = forecast(start(made, fat=4), made, DAY)
    assert isinstance(got, Forecast) and got.fills[fat] == 6 * HOUR
    kept = [advance(start(made, fat=4), made, at).save.economy.stores[fat].start_value for at in (6 * HOUR - 1, 6 * HOUR, 7 * HOUR)]
    assert kept[0] < kept[1] == kept[2]
    full = forecast(start(made, fat=10), made, DAY)
    assert isinstance(full, Forecast) and fat not in full.fills
