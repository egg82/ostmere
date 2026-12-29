"""Two words beside a count (477): what has gone out for want of a store, and what is still standing of what a card cuts down. And a
store that comes by a claim has no rate for the page to write (525)."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import BeatId, StretchId
from ashfall_app.economy.limits.pools import MADE
from ashfall_app.economy.loads.lying import count_of
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.api import view
from ashfall_app.game.joint import settled
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.game.past_opening import past_opening
from tests.story import small
from tests.story.conftest import made

__all__ = ["made"]

WOOD, DAMP, WALL = StoreId("dry_wood"), StoreId("damp_wood"), CardId("drying_wall")


def fires(made: Catalogue, damp_wood: int = 0) -> Save:
    """Three fires want dry wood: the camp fire, the hearth and the smoking rack. With damp wood there, a load lies on the wall."""
    save = past_opening(small.new(made), made)
    opened = frozenset(StretchId(s) for s in ("i-0", "i-1", "i-2"))
    save = replace(save, story=replace(save.story, opened=opened))
    damp = Segment(save.economy.time, damp_wood * QUANTITY_SCALE, 0)
    load = {count_of(made.cards[WALL]): Segment(save.economy.time, 3 * QUANTITY_SCALE, 0)} if damp_wood else {}
    economy = replace(save.economy, cards={**save.economy.cards, CardId("clay_hearth"): CardState(1)}, stores={**save.economy.stores, DAMP: damp, **load})
    return settled(replace(save, economy=economy), made, Seam())


@pytest.mark.parametrize(("cut", "said"), [(59, "About 58 "), (48 * 30, None)])
def test_what_is_left_standing_is_on_the_card_that_cuts_it(made: Catalogue, cut: int, said: str | None) -> None:
    save = fires(made)
    seen = {**save.story.seen, BeatId("K1"): Since(1, 1)}
    save = replace(save, story=replace(save.story, seen=seen))
    save = replace(save, economy=replace(save.economy, tallies={**save.economy.tallies, f"{MADE}cut_wood": cut * QUANTITY_SCALE}))

    def told(of: Save) -> list[str]:
        [card] = [c for c in view(of, made).cards if c.card == "cut_wood"]
        return [line for line in card.lines if "left standing" in line]
    assert [line[:len(said or "")] for line in told(save)] == ([said] if said else [])
    unseen = {beat: since for beat, since in save.story.seen.items() if beat != BeatId("K1")}
    assert not told(replace(save, story=replace(save.story, seen=unseen)))


def test_an_empty_store_says_what_each_taker_would_take_of_it(made: Catalogue) -> None:
    save = fires(made)
    held = replace(save.economy, stores={**save.economy.stores, WOOD: Segment(save.economy.time, 0, 0)})
    [store] = [s for s in wire_view(view(replace(save, economy=held), made)).stores if s.store == WOOD and s.at_place is None]
    assert store.now is not None and store.now.rate == 0
    assert store.wants and all(taker.rate < 0 for taker in store.wants)
    wet = replace(save.economy, stores={**save.economy.stores, WOOD: Segment(save.economy.time, 100 * QUANTITY_SCALE, 0)})
    [full] = [s for s in wire_view(view(replace(save, economy=wet), made)).stores if s.store == WOOD and s.at_place is None]
    assert full.wants == []
