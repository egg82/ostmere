"""Two paid periods of raids on the real sheets, in one step between looks and cut at instants of its own (EN160)."""
import random
from collections import Counter
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import BeatId, StateId, StretchId
from ashfall_app.economy.nights.first import AT_BEND, COME
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import advance, new_save
from ashfall_app.game.calendar import TENTH_DAY, WEEK, since
from ashfall_app.game.save import Save, encode
from tests.economy.small import DAY, HOUR
from tests.game.past_opening import past_opening
from tests.story.conftest import made

__all__ = ["made"]
FIRST = 20 * HOUR
LOOKS = [FIRST + day * DAY + 5 * HOUR for day in (4, 8, 12, 15)]
END = FIRST + (TENTH_DAY + WEEK) * DAY + 2 * HOUR


@pytest.fixture(scope="module")
def begun(made: Catalogue) -> Save:
    """The bend and the camp both have a raid of each period, in a Drift."""
    save = past_opening(new_save(made, 11, FIRST), made)
    states = {StateId("season"): "drift", StateId("posts_way"): "follow", StateId("city_open"): True, StateId("pair_at"): "camp"}
    story = replace(save.story, opened=save.story.opened | {StretchId("ii-5"), StretchId("iii-8")}, states={**save.story.states, **states},
                    seen={**save.story.seen, BeatId("raid_2"): since(save.calendar)})
    stores = {StoreId(name): put(units(900), save.economy.time) for name in ("meals", "charwood")}
    return replace(save, story=story, economy=replace(save.economy, stores={**save.economy.stores, **stores}))


def played(save: Save, made: Catalogue, cuts: list[int]) -> list[Save]:
    """At each instant. Somebody looks in now and then, and nothing is told."""
    out = list[Save]()
    for now in sorted({*LOOKS, *cuts}):
        save = advance(save, made, now).save
        if now in LOOKS:
            save = replace(save, calendar=replace(save.calendar, visited_days=(*save.calendar.visited_days, save.calendar.dawns)))
        out.append(save)
    return out


@pytest.fixture(scope="module")
def whole(begun: Save, made: Catalogue) -> Save:
    return played(begun, made, [END])[-1]


@pytest.fixture(scope="module")
def cut(begun: Save, made: Catalogue) -> list[Save]:
    return played(begun, made, [*random.Random(5).sample(range(1, END), 5), *range(FIRST + HOUR, END, 2 * DAY), END])


def test_one_step_is_many_over_two_paid_periods(cut: list[Save], whole: Save) -> None:
    assert encode(cut[-1]) == encode(whole)


def test_two_raids_and_then_more_come_over_the_two_periods(cut: list[Save], whole: Save) -> None:
    raids = [(now.economy.tallies.get(COME, 0), AT_BEND in now.economy.tallies) for now in cut]
    assert [n for n, _ in raids if not n] and Counter(raids)[(1, True)] and max(raids)[0] > 2
    assert [str(place) for place, _, _ in whole.economy.raids.untold] == ["food", "food", "wood", "wood"], "two raids and then four, less the camp's"
