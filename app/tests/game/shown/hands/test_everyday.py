"""769: after the opening the everyday jobs stay on the work page, as one block, in the order the opening had them (SC24)."""
from dataclasses import replace
from typing import Any

import pytest

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import CrewTarget
from ashfall_app.design.ids import BeatId, CrewId, PlaceId
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import new_save, view
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.economy.small import HOUR
from tests.game.opening.test_handover import made as opening_made, pair
from tests.game.past_opening import past_opening
from tests.game.test_start_share import offered
from tests.story.conftest import made

__all__ = ["made", "offered"]


def block(save: Save, made: Catalogue) -> list[str]:
    return [c.card for c in view(save, made).cards if c.group is not None and c.group.value == "every_day"]


@pytest.fixture(scope="module")
def stood(offered: Save, made: Catalogue) -> list[str]:
    return block(offered, made)


def test_the_block_is_the_towns_jobs_that_the_mix_can_hold_in_the_openings_order(stood: list[str], made: Catalogue) -> None:
    assert stood == [c for c in made.cards if c in stood]
    assert {"cut_wood", "dig_roots", "walk_snares", "cut_poles"} <= set(stood)
    assert "drying_wall" not in stood   # it works by itself, and no mix takes it


def test_no_card_of_the_block_asks_for_anything_as_a_job_to_be_started_does(offered: Save, made: Catalogue) -> None:
    cards = [c for c in view(offered, made).cards if c.card in block(offered, made)]
    assert cards and not any(c.share_ask or c.nobody_on for c in cards)


@pytest.mark.parametrize("moved", [{"place": PlaceId("lift")}, {"doer": ByCrew(CrewTarget(CrewId("n1")), None)}], ids=["elsewhere", "a_crews"])
def test_one_at_another_place_or_a_crews_stays_where_it_is(offered: Save, made: Catalogue, moved: dict[str, Any]) -> None:
    wood = CardId("cut_wood")
    other = replace(made, cards={**made.cards, wood: replace(made.cards[wood], **moved)})
    assert wood not in block(offered, other) and "dig_roots" in block(offered, other)


def test_the_opening_has_no_block(made: Catalogue) -> None:
    assert block(new_save(made, 1, 6 * HOUR), made) == []


def test_a_save_just_past_the_opening_has_it_at_once(made: Catalogue) -> None:
    save = past_opening(new_save(made, 1, 6 * HOUR), made)
    assert "cut_wood" in block(save, made)


def test_the_openings_roast_is_one_of_them_and_comes_first() -> None:
    save = pair("base")[1]
    story = replace(save.story, seen={**save.story.seen, BeatId("t_cook"): Since(0, 1)})
    lit = replace(save.economy, cards={**save.economy.cards, CardId("strike_fire"): CardState(stage=1)})
    there = block(replace(save, economy=lit, story=story), opening_made())
    assert there == ["cook_roots", "cut_wood", "scavenge", "dig_roots", "walk_snares"]
