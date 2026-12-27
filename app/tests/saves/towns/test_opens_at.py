"""When a card that can't be tapped yet could be: "When ready" is offered on that (SC22), as today's page does. An ore an hour comes in."""
from dataclasses import replace
from typing import Any

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.engine.core.ids import CardId
from tests.saves.towns.conftest import Town
from tests.saves.towns.test_queue_rules_http import QUEUE_GAME, Page

ORE = 3_600_000
RACK = CardId("rack")
BY_HAND = replace(QUEUE_GAME, cards={**QUEUE_GAME.cards, RACK: replace(QUEUE_GAME.cards[RACK], passes=False)})
"""`rack` is worked by hand too, as `haul` is."""


def _card(page: Page, name: str) -> dict[str, Any]:
    return next(c for c in page.view["cards"] if c["card"] == name)


def _at(page: Page, second: int) -> dict[str, Any]:
    """`rack`, looked at then."""
    page.town.game.clock.tick(second - page.view["at"])
    page.view = page.town.open()["view"]
    if scene := page.view["scene"]:
        page.done({"kind": "scene_shown", "scene_id": scene["scene_id"]})
    return _card(page, "rack")


def _low(until: int) -> dict[str, Any]:
    when = {"kind": "store", "store": "ore", "over": False, "comes_on": {"kind": "units", "units": 90 * ORE}, "lets_go": {"kind": "units", "units": until * ORE}}
    return {"kind": "set_rules", "owner": "player", "rules": [{"kind": "tap", "when": when, "card": "haul"}]}


def test_a_card_short_of_what_comes_in_says_the_second_it_can_be_tapped(town: Town) -> None:
    page = Page(town, 99)
    when = _card(page, "rack")["opens_at"]
    assert when is not None and when > page.view["at"]
    assert _at(page, when - 1)["one_tap"] is None
    then = _at(page, when)
    assert (then["one_tap"], then["opens_at"]) == ("start", None)


def test_a_line_of_the_mix_and_a_card_that_can_be_tapped_have_no_time(town: Town) -> None:
    page = Page(town, 200)
    assert [_card(page, c)["opens_at"] for c in ("rack", "dig")] == [None, None]


def test_a_card_waits_for_the_task_that_has_the_hands(town: Town) -> None:
    page = Page(town, 400)
    town.serve(catalogue=BY_HAND)
    page.done({"kind": "send", "card": "haul", "person_ids": []})
    haul = _card(page, "haul")
    assert haul["ready_at"] is not None and haul["opens_at"] is None
    assert _card(page, "rack")["opens_at"] == haul["ready_at"]
    assert _card(page, "dig")["opens_at"] == haul["ready_at"], "a line of the mix waits for the hands too"


@pytest.mark.parametrize(("until", "known"), [(9500, False), (10_000, True)])
def test_a_rule_that_lets_go_at_a_share_of_the_room_there_is(town: Town, until: int, known: bool) -> None:
    """`rack` takes 100 ore, which is all that there is room for."""
    page = Page(town, 20)
    assert next(s for s in page.view["stores"] if s["store"] == "ore")["cap"] == 100 * ORE
    sent = _low(100)
    sent["rules"][0]["when"] = {"kind": "store", "store": "ore", "over": False, "comes_on": {"kind": "share", "share": 9000}, "lets_go": {"kind": "share", "share": until}}
    page.done(sent)
    assert town.save().economy.days[PLAYER].on == (0,)
    assert (_card(page, "rack")["opens_at"] is not None) is known


@pytest.mark.parametrize(("until", "known"), [(95, False), (150, True)])
def test_a_rule_that_lets_go_of_the_store_first_leaves_no_time(town: Town, until: int, known: bool) -> None:
    page = Page(town, 20)
    page.done(_low(until))
    assert (_card(page, "rack")["opens_at"] is not None) is known


def test_a_line_run_once_by_hand_says_when_it_lets_the_hands_go(town: Town) -> None:
    page = Page(town, 400)
    town.serve(catalogue=BY_HAND)
    page.done({"kind": "set_queue", "queue": [{"kind": "run", "card": "dig", "times": 1}]})
    assert page.view["days"][0]["job"] == "dig"
    when = _card(page, "rack")["opens_at"]
    assert when is not None and when > page.view["at"]
    assert _card(page, "haul")["opens_at"] == when
    assert _at(page, when - 1)["one_tap"] is None
    assert _at(page, when)["one_tap"] == "start"
