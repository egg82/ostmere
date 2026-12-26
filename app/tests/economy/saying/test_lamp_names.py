"""What the lines say of the road's lamps as they are bound and paid for (EN73, EN162), worked from the sheets by hand."""
from dataclasses import replace

import pytest
from tests.story import small as story

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Value
from ashfall_app.design.ids import StretchId
from ashfall_app.game.api import new_save
from ashfall_app.game.save import Save

from tests.economy.saying.asking import asked, said, tallied


def road(made: Catalogue, lamps: tuple[int, int, int], **states: Value) -> Save:
    save = story.with_states(new_save(made, 7, 20 * 3600), **{f"lamps_{n}": each for n, each in enumerate(lamps, 1)}, **states)
    return replace(save, story=replace(save.story, opened=save.story.opened | {StretchId("iv-7")}))


def test_the_stones_of_the_new_lamps_are_counted_on_from_the_bound_ones(made: Catalogue) -> None:
    """Six stand bound, so the six empty cairns take 7 to 12 stones, one stone a step."""
    save = tallied(road(made, (2, 2, 2), o_cold="lodge"), **{"lodge:bound": 6})
    assert asked(save, made, "lodge_stones_total") == 57
    assert "take 57 stones" in said(save, made, "card_fill_in.3.v2")


def test_a_full_road_takes_no_stones(made: Catalogue) -> None:
    assert asked(tallied(road(made, (4, 4, 4), o_cold="lodge"), **{"lodge:bound": 12}), made, "lodge_stones_total") == 0


@pytest.mark.parametrize(("lamps", "percent"), [((2, 2, 2), 24), ((4, 4, 1), 51), ((0, 0, 0), 0)])
def test_the_beacons_share_is_four_a_lamp_and_fifteen_past_eight(made: Catalogue, lamps: tuple[int, int, int], percent: int) -> None:
    assert asked(road(made, lamps, o_cold="beacon"), made, "beacon_share_total") == percent
