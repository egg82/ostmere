"""SC43: a mix that has stopped stays where it stands in Next, is passed over, and runs again once it is saved without the old job."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.state import CardShare, QueuedMix, StoreAt
from ashfall_app.game.actions import Refusal, SaveMix
from ashfall_app.game.api import act, advance, view
from ashfall_app.game.save import Save
from ashfall_app.engine.core.ids import CardId
from tests.game.stops.test_a_place_taken import OWN, WOOD, after, before, gone, holding
from tests.story.conftest import made

__all__ = ["after", "made"]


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


def test_it_stays_in_next_and_is_passed_over(stopped: Save, made: Catalogue) -> None:
    shown = view(stopped, made)
    assert [row.entry for row in shown.queue.rows] == list(stopped.economy.orders.queue) != []
    assert shown.queue.on is None and list(shown.greyed_mixes) == [OWN]


def test_it_runs_from_next_again_once_it_is_saved_without_the_old_job(stopped: Save, made: Catalogue) -> None:
    got = act(stopped, made, stopped.economy.time, SaveMix(OWN, (CardShare(CardId(WOOD), 5_000),), ""), stopped.actions)
    assert not isinstance(got, Refusal)
    assert view(got.save, made).queue.on == 0
