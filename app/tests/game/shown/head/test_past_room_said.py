"""847: what the page is told of a load before it comes, and of a store past its room. Of one that shares its cap, when it is full."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import Do, Per, StoreTarget
from ashfall_app.design.ids import EffectId, StretchId
from ashfall_app.economy.hands.days import QueuedRun
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.loads.lying import count_of
from ashfall_app.economy.state import CardState
from ashfall_app.economy.stores import POT_STANDS, amount_in, cap, stocked
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import SetQueue
from ashfall_app.game.api import advance, view, visit
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.show.cards import card_view
from ashfall_app.game.show.desk import desk
from ashfall_app.game.show.head.over import hands_leave
from ashfall_app.story.state import Since
from tests.design.saying.test_counted_names import cellared
from tests.game.joined import town_on
from tests.game.late_save import Ids, late_save
from tests.game.past_opening import past_opening
from tests.game.shown.test_people_listed import late as kept_late
from tests.game.taps.test_tap_a_build import did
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
    """The fire draws one an hour and the wall dries nothing unasked: 80 are gone in 80 hours."""
    save = holding(town, dry_wood=80)
    [found] = [s for s in wire_view(view(save, made)).stores if s.store == "dry_wood" and s.at_place is None]
    assert found.now is not None and found.now.rate < 0 and found.empties_at == save.economy.time + 80 * 3600
    assert found.now.limit == ROOM * QUANTITY_SCALE, "what the page counts on comes down to the room and is read again there"
    later = visit(save, made, save.economy.time + 79 * 3600, False).save
    assert amount_in(later.economy, StoreId("dry_wood")) > 0
    assert amount_in(visit(later, made, save.economy.time + 80 * 3600, False).save.economy, StoreId("dry_wood")) == 0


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


JOBS = {"smoke_meat": StoreId("smoked_strips"), "walk_snares": StoreId("meat")}


@pytest.fixture(scope="module")
def on_a_job(made: Catalogue) -> dict[str, Save]:
    """The cold cellar, which meat and strips share, with the player's hands on a job that makes one of them."""
    save = cellared(made, "cold")
    save = replace(save, story=replace(save.story, opened=save.story.opened | {StretchId("i-2"), StretchId("i-3")}))
    done = {CardId(c): CardState(stage=made.cards[CardId(c)].stages or 1) for c in ("refill_rack", "hang_pot")}
    save = holding(replace(save, economy=replace(save.economy, cards={**save.economy.cards, **done})), meat=20, dry_wood=60)
    towns = {"smoke_meat": save, "walk_snares": town_on(save, made, "walk_snares")}   # else the others smoke what the snares bring
    return {job: did(towns[job], made, SetQueue((QueuedRun(CardId(job), times=50),), tapped=True)) for job in JOBS}


@pytest.mark.parametrize(("job", "a_day", "told", "there"), [
    ("smoke_meat", 0, False, {"meat": 60, "smoked_strips": 59.5}),     # the job's own draw lifts the cap
    ("smoke_meat", 240, True, {"meat": 40, "smoked_strips": 75}),     # the other rises, and the cap comes down to it
    ("smoke_meat", -240, False, {"meat": 40, "smoked_strips": 75}),    # and falls to within its own room
    ("smoke_meat", 0, True, {"meat": 20, "smoked_strips": 83.5}),      # within its own room all the while
    ("walk_snares", 0, True, {"meat": 59.5, "smoked_strips": 60, "pelts": 36}),   # past it, and still
    ("walk_snares", 240, True, {"meat": 60, "smoked_strips": 52, "pelts": 36}),   # and the other way round, after whole rounds
])
def test_a_full_store_that_shares_its_cap_is_told_its_true_time_or_none(
        made: Catalogue, on_a_job: dict[str, Save], job: str, a_day: int, told: bool, there: dict[str, float]) -> None:
    store, other = JOBS[job], next(s for s in JOBS.values() if s != JOBS[job])
    if a_day:   # no crew of this town can move the other: a sheet's rate does
        rate = replace(made.effects[EffectId("i-6/r_strips_gone")], per=Per.DAY, amount=Fraction(a_day), reaches=(StoreTarget(other),), when=POT_STANDS)
        made = replace(made, effects={**made.effects, rate.id: rate})
    save = on_a_job[job]
    stores = {StoreId(s): Segment(save.economy.time, round(n * QUANTITY_SCALE), 0) for s, n in there.items()}
    save = replace(save, economy=replace(save.economy, stores={**save.economy.stores, **stores}))
    [found] = [s for s in view(save, made).stores if s.store == store]
    assert hands_leave(desk(save, made, Seam()), made.cards[CardId(job)]) == found.fills_at
    assert (found.fills_at is not None) is told
    if found.fills_at is not None:
        def full(at: int) -> bool:
            later = advance(save, made, at).save
            town = Loop(later.economy, made, facts_of(later, made, Seam())).now().town
            return amount_in(town.economy, store) >= cap(town, store)
        assert full(found.fills_at) and not full(found.fills_at - 1)
