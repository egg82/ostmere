"""What the lines say of the dark lamps on the cold road (EN163), numbered from the gate, worked from the sheets by hand. The
near road is lamps 1 to 4 and the far one 5 to 12."""
from dataclasses import replace

import pytest
from tests.story import small as story

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Value
from ashfall_app.design.ids import StateId
from ashfall_app.design.saying.sums import NoNumber
from ashfall_app.game.api import new_save
from ashfall_app.game.joint import settled
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, decode, encode

from tests.economy.saying.asking import asked, said

NEAR_HELD: dict[str, Value] = {"placed_out": True, "went_near": "john"}
"""Somebody on the near road, who is carried two dark lamps with no odds."""
FED: dict[str, Value] = {"road_hold": "beacon", "road_stretched": True, "feed_item": "beds"}
"""Five dark on the far road, none near, and the beds still to take off: feeding them would leave four."""


def night(made: Catalogue, **states: Value) -> Save:
    """`feed_item` is kept from the night the stone is held, so it is put where kept states are."""
    fixed = {StateId(name): states.pop(name) for name in ("feed_item",) if name in states}
    save = story.with_states(new_save(made, 7, 20 * 3600), **states)
    return replace(save, story=replace(save.story, fixed={**save.story.fixed, **fixed}))


@pytest.mark.parametrize(("states", "lamps"), [
    ({}, "the fourth, the eleventh and the twelfth"), ({"lamps_gone": 2}, "the eleventh and the twelfth"),
    ({"jars": 1, "lamps_called": "maud"}, "the twelfth")])
def test_the_dark_lamps_are_the_last_of_each_road(made: Catalogue, states: dict[str, Value], lamps: str) -> None:
    assert asked(night(made, **states), made, "dark_lamps_names") == lamps
    assert asked(night(made, **states), made, "lamps_going_dark") == lamps


def test_the_lamps_going_dark_are_counted_before_the_orders_give_any_back(made: Catalogue) -> None:
    save = night(made, road_hold="beacon", o_orders="set", night_off="beds")
    assert said(save, made, "threads.2.ask").startswith("The twelfth. Those are the ones")
    with pytest.raises(NoNumber):
        asked(save, made, "dark_lamps_names")


def test_no_dark_lamp_is_named_where_none_is_dark(made: Catalogue) -> None:
    with pytest.raises(NoNumber):
        asked(night(made, jars=1, lenses=1), made, "lamps_going_dark")
    assert said(night(made, jars=1, lenses=1), made, "threads.2.nowork").startswith("[?]. Those are")


@pytest.mark.parametrize("name", ["dark_lamps_names", "lamps_going_dark"])
@pytest.mark.parametrize(("states", "lamps"), [
    ({}, "Mary's, the Frog's and the twelfth"), ({"lamps_gone": 2}, "the Frog's and the twelfth"),
    ({"lamps_gone": 1, "lamps_called": "numbers"}, "the fourth, the eleventh and the twelfth")])
def test_a_named_lamp_is_said_by_its_name_alone_in_a_list(
        made: Catalogue, name: str, states: dict[str, Value], lamps: str) -> None:
    assert asked(night(made, **{"lamps_called": "maud", **states}), made, name) == lamps


def test_a_name_that_starts_a_line_has_its_capital(made: Catalogue) -> None:
    save = night(made, lamps_gone=2, lamps_called="maud")
    assert said(save, made, "threads.2.nowork").startswith("The Frog's and the twelfth.")


@pytest.mark.parametrize(("states", "line", "words"), [
    ({}, "card_cold_road_stop", "stays at the Thin One's,"),
    ({"lamps_gone": 12, **NEAR_HELD}, "card_cold_road_carry", "as far as the Goat's."),
    ({"lamps_gone": 12, **NEAR_HELD}, "card_cold_road_stop", "stays at the gate,"),
    (FED, "card_cold_road_feed", "as far as the eighth lamp,")])
def test_a_cards_words_give_a_named_lamp_by_its_name_alone(
        made: Catalogue, states: dict[str, Value], line: str, words: str) -> None:
    assert words in said(night(made, lamps_called="maud", **states), made, line)


@pytest.mark.parametrize(("states", "line", "lamp"), [
    ({}, "card_cold_road_carry", "the third lamp"), ({}, "card_cold_road_stop", "the third lamp"),
    ({"lamps_gone": 12, **NEAR_HELD}, "card_cold_road_carry", "the second lamp"),
    ({"lamps_gone": 12, **NEAR_HELD}, "card_cold_road_stop", "the gate"),
    ({"lamps_gone": 12, **NEAR_HELD, "o_cold_road": "carry"}, "card_cold_odds_stop", "the second lamp"),
    (NEAR_HELD, "card_cold_road_carry.unplaced", "the tenth lamp"),
    ({"lamps_gone": 2, **NEAR_HELD, "edge_is": "back"}, "card_cold_road_carry", "the eleventh lamp"),
    ({"lamps_gone": 2, "placed_out": True, "went_far": "john"}, "card_cold_road_carry", "the twelfth lamp"),
    ({"lamps_gone": 2, "placed_out": True, "went_far": "john"}, "card_cold_road_stop", "the tenth lamp"),
    (FED, "card_cold_road_carry", "the seventh lamp"), (FED, "card_cold_road_feed", "the eighth lamp")])
def test_each_cards_words_give_the_lamp_that_its_own_answer_reaches(
        made: Catalogue, states: dict[str, Value], line: str, lamp: str) -> None:
    assert f"as far as {lamp}" in (text := said(night(made, **states), made, line)) or f"stays at {lamp}" in text


def stopped(made: Catalogue, light: str, **states: Value) -> Save:
    save = night(made, **states)
    return replace(save, story=replace(save.story, fixed={**save.story.fixed, StateId("light_far"): light}))


@pytest.mark.parametrize(("light", "states", "lamp"), [
    ("near", {"o_cold_road": "stop"}, "the third lamp"),
    ("near", {"o_cold_road": "carry", "lamps_gone": 12, **NEAR_HELD}, "the second lamp"),
    ("far", {"o_cold_road": "stop", "lamps_gone": 2}, "the tenth lamp"),
    ("far", {"o_cold_road": "feed", **FED}, "the eighth lamp"),
    ("far", {"o_cold_road": "carry", "lamps_gone": 2, "placed_out": True, "went_far": "john"}, "the twelfth lamp")])
def test_the_last_lamp_lit_is_where_the_light_stopped(
        made: Catalogue, light: str, states: dict[str, Value], lamp: str) -> None:
    assert asked(stopped(made, light, **states), made, "last_lamp_lit") == lamp


def test_no_lamp_is_the_last_lit_where_the_light_did_not_stop_at_one(made: Catalogue) -> None:
    with pytest.raises(NoNumber):
        asked(stopped(made, "end"), made, "last_lamp_lit")
    assert "start at [?] on" in said(stopped(made, "end"), made, "fin_rim.2.lamp")


def test_the_last_lamp_lit_goes_by_its_name(made: Catalogue) -> None:
    save = stopped(made, "far", o_cold_road="stop", lamps_gone=2, lamps_called="maud")
    assert "start at Toby's on" in said(save, made, "fin_rim.2.lamp")


def held(made: Catalogue, light: str, **states: Value) -> Save:
    """The stone held with the light that far, which the game settles as it does after any change."""
    save = night(made, **states)
    save = replace(save, story=replace(save.story, fixed={**save.story.fixed, StateId("light_cairn"): light}))
    return settled(story.with_states(save, stone_held=True), made, Seam())


@pytest.mark.parametrize(("light", "states", "later", "lamp"), [
    ("far", {"lamps_gone": 2}, {"lamps_gone": 12}, "the tenth lamp"),
    ("near", {}, {"lamps_gone": 12, "o_cold_road": "carry", **NEAR_HELD}, "the third lamp"),
    ("near", {"lamps_gone": 12, **NEAR_HELD}, {"lamps_gone": 0}, "the gate"),
    ("far", {"lamps_gone": 2, "lamps_called": "maud"}, {"lamps_gone": 12}, "Toby's")])
def test_the_lamp_where_the_light_stopped_is_kept_from_the_night(
        made: Catalogue, light: str, states: dict[str, Value], later: dict[str, Value], lamp: str) -> None:
    save = held(made, light, o_cold_road="stop", **states)
    assert asked(save, made, "last_lamp_lit") == lamp
    moved = decode(encode(story.with_states(save, **later)))
    assert asked(moved, made, "last_lamp_lit") == lamp


def test_an_old_save_with_no_lamp_kept_says_what_the_road_comes_to_now(made: Catalogue) -> None:
    save = stopped(made, "far", o_cold_road="stop", lamps_gone=2)
    assert asked(settled(save, made, Seam()), made, "last_lamp_lit") == "the tenth lamp"
    later = settled(story.with_states(save, lamps_gone=12, stone_held=True), made, Seam())
    assert asked(later, made, "last_lamp_lit") != "the tenth lamp"
