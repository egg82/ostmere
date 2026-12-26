"""847: what the page is told of a load before it comes, and of a store past its room."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.stores import amount_in, stocked
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.api import view, visit
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.show.cards import card_view
from ashfall_app.game.show.desk import desk
from tests.game.late_save import Ids, late_save
from tests.game.past_opening import past_opening
from tests.story import small
from tests.story.conftest import made

__all__ = ["made"]


def holding(save: Save, **stores: int) -> Save:
    there = {StoreId(s): Segment(save.economy.time, n * QUANTITY_SCALE, 0) for s, n in stores.items()}
    return replace(save, economy=replace(save.economy, stores={**save.economy.stores, **there}))


@pytest.fixture(scope="module")
def late(made: Catalogue) -> Save:
    return late_save(Ids.of(made))


@pytest.fixture(scope="module")
def town(made: Catalogue) -> Save:
    save = past_opening(small.new(made), made)
    return replace(save, economy=stocked(save.economy, made))


@pytest.mark.parametrize(("card", "meals", "whole"), [
    ("pick_bloom", 30, True),     # comes once: whole, past the room
    ("pick_bloom", 60, True),
    ("drive_elk", 30, True),      # comes again, and is larger than the room: whole while there is any
    ("drive_elk", 1000, False),     # and none once it is full
    ("lay_to_dry", 30, False),    # comes again, and fits in the room: it stops at it
])
def test_a_card_says_which_of_its_loads_goes_in_whole(made: Catalogue, late: Save, card: str, meals: int, whole: bool) -> None:
    d = desk(holding(late, meals=meals, dry_wood=meals), made, Seam())
    seen = card_view(d, made.cards[CardId(card)], None, False)
    store = StoreId("dry_wood" if card == "lay_to_dry" else "meals")
    assert store in dict(seen.makes) and (store in seen.makes_whole) is whole


def test_a_store_past_its_room_that_its_makers_will_keep_is_never_said_to_run_out(made: Catalogue, town: Save) -> None:
    """The fire draws one an hour and the wall makes three, once there is room: from 150 it comes to 36 and stays."""
    save = holding(town, dry_wood=150)
    [found] = [s for s in wire_view(view(save, made)).stores if s.store == "dry_wood" and s.at_place is None]
    assert found.now is not None and found.now.rate < 0 and found.empties_at is None
    assert found.now.limit == 36 * QUANTITY_SCALE, "what the page counts on comes down to the room and no further"
    later = visit(save, made, save.economy.time + 200 * 3600, False).save
    assert amount_in(later.economy, StoreId("dry_wood")) >= 36 * QUANTITY_SCALE
