"""Saves of the build that was live with the bridge in one stage of 58 hand-hours (train 72), as the two stages of 40 and 18 read them."""
import json
from pathlib import Path

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import advance
from ashfall_app.game.save import Save, decode
from tests.design.design_sheets import compiled
from tests.economy.small import HOUR

BRIDGE = CardId("road_bridge")
HAND_HOUR = 3_600_000
LONG = 120 * HOUR


@pytest.fixture(scope="module")
def made() -> Catalogue:
    return compiled()


def text(name: str) -> str:
    return (Path(__file__).parent / f"bridge-{name}.save").read_text()


def bridge(save: Save) -> CardState:
    return save.economy.cards[BRIDGE]


def put_in(save: Save) -> float:
    work = bridge(save).work
    assert work is not None
    return work.start_value / HAND_HOUR


def test_one_begun_short_of_the_first_stage_goes_on_with_it(made: Catalogue) -> None:
    save = decode(text("early"))
    later = advance(save, made, save.economy.time + HOUR).save
    assert bridge(later).stage == 0 and 10 < put_in(save) < put_in(later) < 40


def test_what_was_put_in_beyond_the_first_stage_is_the_second_s(made: Catalogue) -> None:
    save = decode(text("late"))
    later = advance(save, made, save.economy.time + 1).save
    assert bridge(later).stage == 1
    assert put_in(later) == pytest.approx(put_in(save) - 40, abs=0.01)


def test_one_that_is_done_and_b17_has_come_after_is_whole() -> None:
    doc = json.loads(text("done"))
    doc["story"]["seen"]["B17"] = {"dawn": 1, "visited": 1}
    assert bridge(decode(json.dumps(doc))).stage == 2


@pytest.fixture(scope="module")
def built_again(made: Catalogue) -> Save:
    save = decode(text("done"))
    return advance(save, made, save.economy.time + LONG).save


def test_one_done_that_b17_has_not_come_after_builds_the_second_stage(built_again: Save) -> None:
    assert bridge(built_again).stage == 2
