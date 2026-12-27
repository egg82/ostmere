"""Saves of the build that was live with road_bridge in one stage of 58 hand-hours (train 72) load and play on with its two."""
from pathlib import Path

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import advance
from ashfall_app.game.save import decode
from tests.design.design_sheets import compiled
from tests.economy.small import HOUR

BRIDGE = CardId("road_bridge")


@pytest.fixture(scope="module")
def made() -> Catalogue:
    return compiled()


@pytest.mark.parametrize(("name", "stage"), [("early", 0), ("late", 1), ("done", 1)])
def test_it_loads_and_the_bridge_goes_on(made: Catalogue, name: str, stage: int) -> None:
    save = decode((Path(__file__).parent / f"bridge-{name}.save").read_text())
    later = advance(save, made, save.economy.time + HOUR).save
    assert later.economy.cards[BRIDGE].stage == stage
