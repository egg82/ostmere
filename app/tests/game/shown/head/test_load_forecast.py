"""What a lying load makes is in the store's "full in" only if the store is full before the load ends, or a rule of the player's lays
the next. Else the time is that of the rest."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import AmountMark, Day, OnStore, StoreShare, TapRule
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.api import goals, view
from ashfall_app.game.save import Save
from ashfall_app.game.screen import StoreView
from tests.game.shown.head.loads import WALL, cutting, holding, loaded, row
from tests.game.test_start_share import offered
from tests.story.conftest import made

__all__ = ["cutting", "made", "offered"]


@pytest.fixture(scope="module")
def room(cutting: Save, made: Catalogue) -> int:
    top = row(view(cutting, made), "dry_wood").cap
    assert top is not None
    return top // QUANTITY_SCALE


def ruled(save: Save) -> Save:
    rule = TapRule(OnStore(StoreId("dry_wood"), False, AmountMark(60 * QUANTITY_SCALE), AmountMark(70 * QUANTITY_SCALE)), WALL)
    days = save.economy.days
    day = replace(days.get(PLAYER, Day(None)), rules=(rule,))
    return replace(save, economy=replace(save.economy, days={**days, PLAYER: day}))


def dry(save: Save, made: Catalogue) -> StoreView:
    return row(view(save, made), "dry_wood")


def times(store: StoreView) -> tuple[int | None, int | None]:
    return store.fills_at, store.empties_at


def test_a_load_that_ends_first_is_left_out_of_the_time(cutting: Save, made: Catalogue) -> None:
    bare, lying = dry(cutting, made), dry(loaded(cutting, made), made)
    assert bare.now is not None and lying.now is not None
    assert lying.now.rate > bare.now.rate, "the amount moves as the load has it"
    assert times(lying) == times(bare)
    assert lying.now.rate + lying.carted == bare.now.rate + bare.carted, "the figure beside the time goes by the same law"


def test_a_store_full_before_the_load_ends_says_when(cutting: Save, room: int, made: Catalogue) -> None:
    near = holding(cutting, "dry_wood", room - 0.25)
    store = dry(loaded(near, made), made)
    assert store.now is not None and store.now.rate > 0
    assert store.fills_at is not None and store.empties_at is None


def test_with_a_rule_to_lay_the_next_the_load_counts(cutting: Save, made: Catalogue) -> None:
    store = dry(ruled(loaded(cutting, made)), made)
    assert store.now is not None and store.now.rate > 0
    assert store.fills_at is not None and store.empties_at is None


def lands(save: Save, made: Catalogue) -> dict[int, int]:
    """When each share of the dry store is come to with no mix of the player's. A mix with a job past the opening has no goals."""
    days = {**save.economy.days, PLAYER: replace(save.economy.days.get(PLAYER, Day(None)), active=None)}
    idle = replace(save, economy=replace(save.economy, days=days))
    return {goal.until.share_bp: goal.lands_at for goal in goals(idle, made)
            if isinstance(goal.until, StoreShare) and goal.until.store == "dry_wood"}


def test_a_goal_a_load_ends_short_of_has_no_time_from_it(cutting: Save, made: Catalogue) -> None:
    assert lands(loaded(cutting, made), made) == lands(cutting, made)


def test_a_goal_reached_before_the_load_ends_says_when(cutting: Save, room: int, made: Catalogue) -> None:
    near = holding(cutting, "dry_wood", room / 4 - 0.25)
    assert 2_500 in lands(loaded(near, made), made)


def test_with_a_rule_to_lay_the_next_a_goal_counts_the_load(cutting: Save, made: Catalogue) -> None:
    assert 2_500 in lands(ruled(loaded(cutting, made)), made)


def test_with_a_rule_the_load_s_wood_is_net_of_what_the_next_takes(cutting: Save, made: Catalogue) -> None:
    bare, store = row(view(loaded(cutting, made), made), "damp_wood"), row(view(ruled(loaded(cutting, made)), made), "damp_wood")
    assert bare.now is not None and store.now is not None and not bare.carted
    assert store.now.rate == bare.now.rate and store.carted < 0, "the amount moves by the look's rate, and the figure has the take"
    assert (store.fills_at is None) == (store.now.rate + store.carted <= 0), "the time goes the way the figure says"


def test_what_a_rule_s_loads_take_of_a_full_store_is_not_wasted(cutting: Save, made: Catalogue) -> None:
    top = row(view(cutting, made), "damp_wood").cap
    assert top is not None
    shown = view(ruled(loaded(holding(cutting, "damp_wood", top / QUANTITY_SCALE), made)), made)
    store, gathered = row(shown, "damp_wood"), row(view(cutting, made), "damp_wood").now
    assert store.now is not None and gathered is not None and not store.now.rate
    assert not [waste for day in shown.days for waste in day.full if waste[1] == "damp_wood"], "the loads take more than is gathered"
    assert -gathered.rate < store.carted < 0, "the figure is what is gathered less what the loads take"
