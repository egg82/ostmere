"""The leg that the iron pins go on, and the raid they turn away there (EN160)."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import BillId
from ashfall_app.economy.nights.road import ahead
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import run, town
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.segments import Segment
from tests.economy.nights.road import DAY, ROAD_TOWN, dawns
from tests.economy.nights.test_road_where import BOTH, FOOD, WOOD, went
from tests.economy.small import there
from tests.economy.towns import facts_of, holding

PINS: Mapping[Name, Value] = {(Fact.OPENED, "iii-2"): True, (Fact.DONE, "iron_pins"): True}


def now(made: Catalogue, economy: Economy, more: Mapping[Name, Value], after: int = 0) -> Economy:
    """What the town does at this instant, and in the seconds `after` it."""
    return run(economy, made, facts_of(made, {**ROAD_TOWN, **PINS, **more}), economy.time + after, 1).economy


def pinned(made: Catalogue, economy: Economy, more: Mapping[Name, Value]) -> str | None:
    said = ahead(town(economy, made, facts_of(made, {**ROAD_TOWN, **PINS, **more})))
    assert said is not None
    return said.pins


@pytest.mark.parametrize(("more", "meals", "charwood", "leg"), [
    ({}, 900, 900, "wood"), ({}, 900, 40, "food"), (WOOD, 900, 900, "food"), (FOOD, 900, 40, "wood"),
    (BOTH, 900, 900, "wood"), (BOTH, 900, 40, "food"), ({}, 0, 0, "food")])
def test_they_go_where_the_next_raid_would_of_the_legs_with_no_guard(
        made: Catalogue, more: Mapping[Name, Value], meals: int, charwood: int, leg: str) -> None:
    """With both guarded, on the one worth more. With nothing on either, on the first of the list."""
    assert pinned(made, now(made, holding(meals=meals, charwood=charwood), more), more) == leg


def test_the_forecast_lists_them_on_the_leg_the_raid_goes_for(made: Catalogue) -> None:
    put = now(made, holding(meals=900, charwood=900), {})
    said = ahead(town(put, made, facts_of(made, {**ROAD_TOWN, **PINS})))
    assert said is not None and (said.place, said.standing, said.turned, dict(said.takes)) == (said.pins, ("pins",), True, {})


def test_they_turn_one_away_and_the_rest_pass_it_by(made: Catalogue) -> None:
    last = dawns(made, now(made, holding(meals=900, charwood=900), {}), 8, PINS)[-1]
    assert went(last) == ["wood", "food", "food", "food"] and (there(last, "charwood"), there(last, "meals")) == (900, 756)


def test_they_stay_where_they_were_put_though_a_raid_would_now_go_elsewhere(made: Catalogue) -> None:
    """Made as the food was worth more. Six hours on the wood is, and a guard goes with the food."""
    start = now(made, holding(meals=900, charwood=40), {})
    later = now(made, replace(start, stores=holding(meals=900, charwood=900).stores), {}, DAY // 4)
    assert pinned(made, later, {}) == "food" and pinned(made, now(made, later, FOOD), FOOD) == "food"
    last = dawns(made, later, 3, {**PINS, **FOOD})[-1]
    assert went(last) == ["wood"] and there(last, "charwood") == 852


def test_a_guard_there_turns_the_first_away_and_the_pins_are_kept(made: Catalogue) -> None:
    start = now(made, holding(charwood=900), BOTH)
    last = dawns(made, start, 3, {**PINS, **BOTH})[-1]
    assert went(last) == ["wood"] and last.raids.spent_guards == {"guard_wood"}
    assert went(dawns(made, last, 2, PINS)[-1]) == ["wood", "wood"] and there(dawns(made, last, 2, PINS)[-1], "charwood") == 900


def test_a_payment_puts_them_down_anew_and_they_turn_one_away_again(made: Catalogue) -> None:
    ended = dawns(made, now(made, holding(meals=900, charwood=900), {}), 8, PINS, paid=frozenset({7}))[-1]
    scarce = replace(ended, stores=put_by(ended, charwood=20))
    assert pinned(made, ended, {}) is None and pinned(made, now(made, scarce, {}), {}) == "food"
    assert went(dawns(made, now(made, ended, {}), 8, PINS)[-1])[4:] == ["wood", "food", "food", "food"]


def test_none_are_put_down_while_they_are_not_paid_for(made: Catalogue) -> None:
    ended = dawns(made, now(made, holding(meals=900, charwood=900), {}), 8, PINS, paid=frozenset({7}))[-1]
    unpaid = now(made, replace(ended, unpaid=frozenset({BillId("pins")})), {})
    assert pinned(made, unpaid, {}) is None
    assert pinned(made, now(made, replace(unpaid, unpaid=frozenset()), {}), {}) == "wood"


def test_one_long_step_and_many_short_ones_put_them_on_the_same_leg(made: Catalogue) -> None:
    start = holding(meals=900, charwood=900)
    many = now(made, start, {})
    for _ in range(12):
        many = now(made, many, {}, 3600)
    assert many == now(made, now(made, start, {}), {}, 12 * 3600) and pinned(made, many, {}) == "wood"


def put_by(economy: Economy, **stores: int) -> Mapping[StoreId, Segment]:
    return {**economy.stores, **holding(economy.time, **stores).stores}
