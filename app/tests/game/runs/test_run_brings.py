"""What a trade run brings home (iii-8): r_run_oil and r_run_ruddle, paid as each run comes back."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.stores import amount_in, put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.save import Save
from tests.economy.small import DAY
from tests.game.runs.test_run_again import on, sent_once
from tests.story import small as story
from tests.story.conftest import made

__all__ = ["made"]


@pytest.fixture(scope="module")
def sent(made: Catalogue) -> Save:
    return sent_once(made)


def after_each(save: Save, made: Catalogue) -> list[tuple[float, float]]:
    """What is in store as the first run is out, once it is back, and once the second is. What a run brought is used up before the
    next, as its oil has room for no more than a run and a half."""
    out = list[tuple[float, float]]()
    for days in (0, 2, 3):
        save = on(save, made, days * DAY)
        oil, ruddle = (amount_in(save.economy, StoreId(s)) / QUANTITY_SCALE for s in ("eel_oil", "ruddle"))
        out.append((oil, ruddle))
        stores = {**save.economy.stores, **{StoreId(s): put(0, save.economy.time) for s in ("eel_oil", "ruddle")}}
        save = replace(save, economy=replace(save.economy, stores=stores))
    return out


def test_each_run_brings_its_oil_and_ruddle_home(made: Catalogue, sent: Save) -> None:
    assert after_each(sent, made) == [(0, 0), (24, 16), (24, 16)]


def test_a_run_for_wraps_brings_neither(made: Catalogue, sent: Save) -> None:
    assert after_each(story.with_states(sent, trade_take="wraps"), made) == [(0, 0)] * 3
