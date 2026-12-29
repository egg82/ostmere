"""What the road's page can say of the next raid, against the next raid with nothing changed (SC35)."""
from collections.abc import Mapping

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Name, Value
from ashfall_app.design.ids import PlaceId
from ashfall_app.economy.nights.raids import ROAD
from ashfall_app.economy.nights.road import Ahead, ahead
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import town
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from tests.economy.nights.road import NO_LINE, ROAD_TOWN, dawns
from tests.economy.nights.test_road_takes import TRIED
from tests.economy.nights.test_road_where import BOTH, FOOD, WOOD
from tests.economy.towns import facts_of, holding

NONE: Mapping[Name, Value] = {}
ROADS = (PlaceId("food"), PlaceId("wood"), PlaceId("larder"), PlaceId("gap"))


def forecast(made: Catalogue, economy: Economy, more: Mapping[Name, Value]) -> Ahead | None:
    return ahead(town(economy, made, facts_of(made, {**ROAD_TOWN, **more})))


@pytest.mark.parametrize(("more", "meals", "charwood"), [
    *((more, *stores) for more in (NONE, FOOD, WOOD, BOTH, TRIED) for stores in ((900, 900), (60, 30))), (NONE, 0, 5), (WOOD, 0, 5), (NONE, 0, 0)])
def test_the_next_raid_does_what_was_forecast(made: Catalogue, more: Mapping[Name, Value], meals: int, charwood: int) -> None:
    economy, raids = holding(meals=meals, charwood=charwood), 0
    for _ in range(8):
        said = forecast(made, economy, more)
        after = dawns(made, economy, 1, more)[-1]
        assert said is not None and not (said.turned and said.takes)
        if new := after.raids.untold[len(economy.raids.untold):]:
            raids += 1
            assert new == ((said.place, *next(iter(said.takes.items()), (None, 0))),)
        elif after.raids.due_part.get(ROAD, 0) < economy.raids.due_part.get(ROAD, 0):
            assert said.place is None or said.place == "larder" and not said.takes, "it finds no way in, and nobody hears of it"
        economy = after
    assert bool(raids) == bool(meals + charwood)


def test_it_says_what_guards_each_place_and_what_would_go(made: Catalogue) -> None:
    start = holding(meals=900, charwood=900)
    assert forecast(made, start, FOOD) == Ahead(ROADS[1], {StoreId("charwood"): units(48)}, dict(zip(ROADS, ("escort", None, None, None))))
    assert forecast(made, start, BOTH) == Ahead(ROADS[1], {}, dict(zip(ROADS, ("dust", "escort", None, None))),
                                                    standing=("escort",), turned=True)


def test_a_guard_moved_after_its_turn_is_shown_as_none(made: Catalogue) -> None:
    used = dawns(made, holding(meals=900, charwood=900), 3, WOOD)[-1]
    said = forecast(made, used, FOOD)
    assert said is not None and said.guards == dict.fromkeys(ROADS)


def test_there_is_none_without_the_road(made: Catalogue) -> None:
    assert forecast(made, holding(meals=900), NO_LINE) is None
