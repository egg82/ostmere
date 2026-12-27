"""SC43: a mix that has stopped stays where it stands in Next, is passed over, and runs again once it is saved without the old job."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.state import QueuedMix, StoreAt
from ashfall_app.game.api import advance, view
from ashfall_app.game.save import Save
from tests.game.stops.test_a_place_taken import OWN, WOOD, after, before, gone, holding
from tests.story.conftest import made


@pytest.fixture(scope="module")
def stopped(after: Save, made: Catalogue) -> Save:
    """The player's mix, lined up until a store that it can't fill in a second, has just stopped."""
    standing = made.cards[WOOD].standing
    assert standing
    save = holding(before(after, "cook_roots"), "cook_roots", WOOD)
    queue = (QueuedMix(OWN, StoreAt(standing.makes[0][0], 10**15)),)
    save = replace(save, economy=replace(save.economy, orders=replace(save.economy.orders, queue=queue), days={}))
    assert view(save, made).queue.on == 0
    return advance(gone(save, "cook_roots"), made, save.economy.time + 1).save
