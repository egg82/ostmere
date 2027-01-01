"""A time is said of a store, or of a goal for it, only if the store is there before its rate is known to end, as at the end of a lying load
(953), and at the dusk or dawn that starts or stops what it burns by night. So does a need that is about to come, of the stores that hands work. What a rule's loads take is in the figure of the store they take
from."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.needs.town import LEFT
from ashfall_app.economy.plan import NIGHTFALL
from ashfall_app.economy.state import AmountMark, CardState, Day, OnStore, StoreShare, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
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


def ruled(save: Save, under: int = 60) -> Save:
    rule = TapRule(OnStore(StoreId("dry_wood"), False, AmountMark(under * QUANTITY_SCALE), AmountMark(70 * QUANTITY_SCALE)), WALL)
    days = save.economy.days
    day = replace(days.get(PLAYER, Day(None)), rules=(rule,))
    return replace(save, economy=replace(save.economy, days={**days, PLAYER: day}))


def dry(save: Save, made: Catalogue) -> StoreView:
    return row(view(save, made), "dry_wood")


def times(store: StoreView) -> tuple[int | None, int | None]:
    return store.fills_at, store.empties_at


def idle(save: Save) -> Save:
    """With no mix of the player's on, as goals are worked out. A mix with a job past the opening has none."""
    days = {**save.economy.days, PLAYER: replace(save.economy.days.get(PLAYER, Day(None)), active=None)}
    return replace(save, economy=replace(save.economy, days=days))


def lands(save: Save, made: Catalogue) -> dict[int, int]:
    """When each share of the dry store is come to."""
    return {goal.until.share_bp: goal.lands_at for goal in goals(save, made)
            if isinstance(goal.until, StoreShare) and goal.until.store == "dry_wood"}


def test_a_time_that_a_load_ends_short_of_is_not_said_and_one_before_it_is(cutting: Save, room: int, made: Catalogue) -> None:
    far = idle(loaded(cutting, made))
    assert times(dry(far, made)) == (None, None) and not lands(far, made)
    near = idle(loaded(holding(cutting, "dry_wood", room - 0.25), made))
    store = dry(near, made)
    assert store.fills_at is not None and lands(near, made)[10_000] == store.fills_at


def test_no_empty_is_said_of_a_store_that_a_rule_s_load_fills_first(cutting: Save, made: Catalogue) -> None:
    bare, store = dry(cutting, made), dry(ruled(cutting, 1), made)
    assert bare.now is not None and store.now is not None and bare.empties_at is not None and store.now.rate == bare.now.rate < 0
    falls = bare.empties_at - cutting.economy.time
    assert store.empties_at is None and store.rate_until is not None
    assert abs(store.rate_until - cutting.economy.time - falls / 3) <= 2, "it holds 1.5, and the load is laid as it is under 1"


def test_tiredness_about_to_come_leaves_a_time_said_as_it_was(cutting: Save, made: Catalogue) -> None:
    def tired(save: Save) -> Save:
        return replace(save, economy=replace(save.economy, tallies={**save.economy.tallies, f"{LEFT}tired": 5}))

    gathered, burned = loaded(cutting, made), dry(cutting, made).empties_at
    filling = row(view(gathered, made), "damp_wood").fills_at
    assert filling is not None and row(view(tired(gathered), made), "damp_wood").fills_at == filling, "at this pace (1083)"
    assert burned is not None and dry(tired(cutting), made).empties_at == burned


def test_with_a_rule_the_load_s_wood_is_net_of_what_the_next_takes(cutting: Save, made: Catalogue) -> None:
    bare, store = row(view(loaded(cutting, made), made), "damp_wood"), row(view(ruled(loaded(cutting, made)), made), "damp_wood")
    assert bare.now is not None and store.now is not None and not bare.carted
    assert store.now.rate == bare.now.rate and store.carted < 0, "the amount moves by the look's rate, and the figure has the take"
    assert (store.fills_at is None) == (store.now.rate + store.carted <= 0), "the time goes the way the figure says"


def test_no_empty_is_said_of_a_store_that_the_next_load_only_waits_for(cutting: Save, made: Catalogue) -> None:
    store = row(view(ruled(loaded(holding(cutting, "damp_wood", 0.5), made)), made), "damp_wood")
    assert store.now is not None and store.now.rate > 0 > store.now.rate + store.carted
    assert store.empties_at is None, "a load is laid whole, so what comes by itself never lets the store get to nothing"


def test_what_a_rule_s_loads_take_of_a_full_store_is_not_wasted(cutting: Save, made: Catalogue) -> None:
    top = row(view(cutting, made), "damp_wood").cap
    assert top is not None
    shown = view(ruled(loaded(holding(cutting, "damp_wood", top / QUANTITY_SCALE), made)), made)
    store, gathered = row(shown, "damp_wood"), row(view(cutting, made), "damp_wood").now
    assert store.now is not None and gathered is not None and not store.now.rate
    assert not [waste for day in shown.days for waste in day.full if waste[1] == "damp_wood"], "the loads take more than is gathered"
    assert -gathered.rate < store.carted < 0, "the figure is what is gathered less what the loads take"


def test_a_store_that_burns_by_night_has_its_time_end_at_the_light_s_turn_and_no_other(cutting: Save, made: Catalogue) -> None:
    turn = cutting.economy.time + 100
    fired = {**cutting.economy.cards, CardId("watch_fire"): CardState(stage=2)}
    for dusk in (turn, turn - NIGHTFALL):   # by day, and in the dark
        shown = view(replace(cutting, economy=replace(cutting.economy, dusk=dusk, cards=fired)), made)
        assert row(shown, "dry_wood").rate_until == turn
        assert row(shown, "meat").rate_until != turn
