"""847: what the page is told of a load before it comes, and of a store past its room."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import Do
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.loads.lying import count_of
from ashfall_app.economy.state import CardState
from ashfall_app.economy.stores import amount_in, stocked
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.api import view, visit
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.show.cards import card_view
from ashfall_app.game.show.desk import desk
from ashfall_app.story.state import Since
from tests.game.late_save import Ids, late_save
from tests.game.past_opening import past_opening
from tests.game.shown.test_people_listed import late as kept_late
from tests.story import small
from tests.story.conftest import made

__all__ = ["made"]

ROOM = 72
"""What the camp stores hold from the hand-over on."""


def holding(save: Save, **stores: int) -> Save:
    there = {StoreId(s): Segment(save.economy.time, n * QUANTITY_SCALE, 0) for s, n in stores.items()}
    return replace(save, economy=replace(save.economy, stores={**save.economy.stores, **there}))


@pytest.fixture(scope="module")
def late(made: Catalogue) -> Save:
    """With the room behind the door relined, which adds 100 meals."""
    save = late_save(Ids.of(made))
    return replace(save, economy=replace(save.economy, cards={**save.economy.cards, CardId("reline"): CardState(stage=1)}))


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
    room = EffectId("ii-7/r_room_open")
    made = replace(made, effects={**made.effects, room: replace(made.effects[room], op=Do.SET)})   # the town's meals have no limit it could add to
    d = desk(holding(late, meals=meals, dry_wood=meals), made, Seam())
    seen = card_view(d, made.cards[CardId(card)], None, False)
    store = StoreId("dry_wood" if card == "lay_to_dry" else "meals")
    assert store in dict(seen.makes) and (store in seen.makes_whole) is whole


def test_a_store_past_its_room_with_no_load_on_its_maker_runs_out_when_it_is_said_to(made: Catalogue, town: Save) -> None:
    """The fire draws one an hour and the wall dries nothing unasked: 150 are gone in 150 hours."""
    save = holding(town, dry_wood=150)
    [found] = [s for s in wire_view(view(save, made)).stores if s.store == "dry_wood" and s.at_place is None]
    assert found.now is not None and found.now.rate < 0 and found.empties_at == save.economy.time + 150 * 3600
    assert found.now.limit == ROOM * QUANTITY_SCALE, "what the page counts on comes down to the room and is read again there"
    later = visit(save, made, save.economy.time + 149 * 3600, False).save
    assert amount_in(later.economy, StoreId("dry_wood")) > 0
    assert amount_in(visit(later, made, save.economy.time + 150 * 3600, False).save.economy, StoreId("dry_wood")) == 0


@pytest.fixture(scope="module")
def building(made: Catalogue) -> Save:
    """i-2 open with its scenes seen, so that builds are up that take what a full store has no room for."""
    save = past_opening(kept_late(made, 0), made)
    upto = [s.id for s in made.stretches][:3]
    seen = {**{b.id: Since(0, 1) for b in made.beats.values() if b.stretch in upto}, **save.story.seen}
    return replace(save, story=replace(save.story, seen=seen, opened=save.story.opened | set(upto), unshown=()))


def test_a_store_past_its_room_that_builds_are_up_for_is_not_said_to_run_out(made: Catalogue, building: Save) -> None:
    """Builds take only what a full store has no room for: they never draw the stock down from there."""
    save = holding(building, dry_wood=ROOM + 1)
    lying = {count_of(made.cards[CardId("drying_wall")]): Segment(save.economy.time, 3 * QUANTITY_SCALE, 0)}   # it makes what they take of
    save = replace(save, economy=replace(save.economy, stores={**save.economy.stores, **lying}))
    assert [c for (c, s), _ in desk(save, made, Seam()).at.table.piles.items() if s == "dry_wood"], "no build takes any: nothing is tried"
    [found] = [s for s in wire_view(view(save, made)).stores if s.store == "dry_wood" and s.at_place is None]
    assert found.now is not None and found.now.rate < 0 and found.empties_at is None
    later = visit(save, made, save.economy.time + 20 * 3600, False).save   # past 18h 30m, when it was said to run out
    assert amount_in(later.economy, StoreId("dry_wood")) > 0, "it has not run out"
