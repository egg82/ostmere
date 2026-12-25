"""The shut face says why (`face_fell`, EN126), and what `oil_low` means after `where_house` (EN129): an empty store at a dusk
with no way to close the gap in use."""
import math
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.economy.cards import chosen
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import dawn
from ashfall_app.design.ids import StateId
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.units import units
from ashfall_app.story.lines import versions
from tests.economy.small import OPEN, Played, begun, counted, went
from tests.economy.test_dusk import FOG, NIGHT_FACE, TOWN, dark, fogged, needs, next_dawn
from tests.economy.towns import facts_of, holding, past

FACE_LINE = "card_oil_store_out.face"


def said(loop: Played) -> set[str]:
    """What the oil store's card says of the oil having run short."""
    lines = versions(loop.plan.catalogue, "card:oil_store", loop.now().town.facts)
    return {line.id for line in lines if line.id.startswith("card_oil_store_out")}


def player_sets(loop: Played, face: str) -> Played:
    economy = chosen(loop.economy, CardId("oil_store"), StateId("night_face"))
    return begun(economy, loop.plan.catalogue, {**loop.given, NIGHT_FACE: face})


@pytest.mark.parametrize("face", ["open", "shut"])
def test_a_face_that_fell_is_told_until_the_player_sets_it(made: Catalogue, face: str) -> None:
    loop = fogged(made, math.ceil(needs(made)[1]))
    assert not counted(loop, "face_fell") and said(loop) == set()
    loop = went(loop, 12)
    assert counted(loop, "face_fell") and said(loop) == {FACE_LINE} and dark(loop) == set()
    loop = went(player_sets(went(loop, 6), face), 0)
    assert not counted(loop, "face_fell") and said(loop) == set() and loop.given[NIGHT_FACE] == face


def test_a_face_opened_again_falls_again_at_the_next_short_dusk(made: Catalogue) -> None:
    loop = went(player_sets(went(fogged(made, math.ceil(needs(made)[1])), 18), "open"), 0)
    assert not counted(loop, "face_fell")
    loop = went(next_dawn(went(loop, 6)), 12)
    assert counted(loop, "face_fell") and loop.given[NIGHT_FACE] == "shut"


def test_a_face_the_player_shut_did_not_fall(made: Catalogue) -> None:
    loop = went(fogged(made, math.ceil(needs(made)[1]), {**FOG, NIGHT_FACE: "shut"}), 12)
    assert not counted(loop, "face_fell") and said(loop) == set()


def test_with_the_oil_out_the_card_says_that_instead(made: Catalogue) -> None:
    loop = went(fogged(made, 0), 12)
    assert counted(loop, "face_fell") and said(loop) == {"card_oil_store_out.dark"}


HOUSE: Name = (Fact.SEEN, "where_house")
AFTER: dict[Name, Value] = {**FOG, HOUSE: True, (Fact.OPENED, "iv-7"): True, (Fact.SEEN, "north_gate"): True,
                            (Fact.STATE, "o_cold"): "beacon"}
"""No way to close the gap in use."""
WAYS: tuple[tuple[str, Value], ...] = (("o_cold", "lodge"), ("road_oil", "spirit"), ("road_oil", "dark"), ("oil_by", "cinders"),
                                       ("lamps_lit", "second"), ("vincent_high", True), ("ursula_high", True))


def way(state: str, value: Value) -> Mapping[Name, Value]:
    return {**AFTER, (Fact.STATE, state): value}


def north(made: Catalogue, oil: int, facts: Mapping[Name, Value] = AFTER) -> Played:
    return begun(past(holding(lamp_nights=oil), "iv-5/r_oil_start"), made, facts)


def far(loop: Played) -> Value | frozenset[str]:
    return loop.now().town.facts.value((Fact.STATE, "far_lamps"))


def test_after_where_house_only_an_empty_store_puts_the_far_lamps_out(made: Catalogue) -> None:
    loop = went(north(made, 1), 12)
    assert "oil_low" not in dark(loop) and far(loop) == "lit"
    loop = went(north(made, 0), 12)
    assert "oil_low" in dark(loop) and far(loop) == "dark"


@pytest.mark.parametrize(("state", "value"), WAYS)
def test_a_way_in_use_keeps_the_far_lamps_lit_on_an_empty_store(made: Catalogue, state: str, value: Value) -> None:
    assert "oil_low" not in dark(went(north(made, 0, way(state, value)), 12))


@pytest.mark.parametrize(("state", "value"), WAYS)
def test_it_clears_as_soon_as_a_way_comes_to_hold(made: Catalogue, state: str, value: Value) -> None:
    loop = went(north(made, 0), 15)
    loop = went(begun(loop.economy, made, way(state, value)), 0)
    assert "oil_low" not in dark(loop)
    assert "oil_low" not in dark(went(begun(loop.economy, made, AFTER), 1)), "the way going again puts nothing out before a dusk"


def stocked(economy: Economy, oil: int) -> Economy:
    return replace(economy, stores={**economy.stores, StoreId("lamp_nights"): put(units(oil), economy.time)})


def test_ten_nights_of_an_empty_store_and_no_way_stay_dark(made: Catalogue) -> None:
    """`far_lamps=dark` makes `oil_falls` 0 too. It is no way, or the lamps would be lit and dark by turns."""
    loop = went(north(made, 0), 12)
    for _ in range(10):
        for _ in range(24):
            loop = went(loop, 1)
            assert far(loop) == "dark" and "oil_low" in dark(loop)
            if loop.economy.time % 86_400 == 0:
                facts = facts_of(made, loop.given)
                loop = begun(stocked(dawn(loop.economy, made, facts, frozenset(), 1).economy, 0), made, loop.given)


def test_one_long_step_of_an_empty_store_equals_many_short_ones(made: Catalogue) -> None:
    long = went(north(made, 0), 20)
    short = north(made, 0)
    for _ in range(20):
        short = went(short, 1)
    assert long.economy == short.economy


def test_three_nights_of_the_whole_road_clear_it_too() -> None:
    """Four lamp-nights a night by the road. What was dark before `where_house` waits for the same."""
    told = {**OPEN, HOUSE: True}
    assert "oil_low" not in dark(went(begun(holding(lamp_nights=7), TOWN, told), 12))
    for oil, low in ((11, True), (12, False)):
        loop = went(begun(holding(lamp_nights=7), TOWN), 24)
        assert "oil_low" in dark(loop)
        next_day = dawn(loop.economy, TOWN, facts_of(TOWN, told), frozenset(), 1).economy
        assert ("oil_low" in dark(went(begun(stocked(next_day, oil), TOWN, told), 12))) is low
