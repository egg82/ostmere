"""When a card that can't be tapped yet could be: "When ready" is offered on that (SC22), as today's page does. An ore an hour comes in."""
from dataclasses import replace
from fractions import Fraction
from typing import Any

import pytest

from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import OPENING
from ashfall_app.engine.core.ids import CardId
from tests.economy.small import line as line_of
from tests.saves.towns.conftest import Town
from tests.saves.towns.test_queue_rules_http import QUEUE_GAME, Page

ORE = 3_600_000
RACK = CardId("rack")
BY_HAND = replace(QUEUE_GAME, cards={**QUEUE_GAME.cards, RACK: replace(QUEUE_GAME.cards[RACK], passes=False)})
"""`rack` is worked by hand too, as `haul` is."""
ONCE = replace(QUEUE_GAME, cards={**QUEUE_GAME.cards, RACK: replace(QUEUE_GAME.cards[RACK], passes=False, stages=1)})
"""`rack` ends, so what comes in gathers for it while it waits in Next."""
DUG = replace(ONCE, cards={**ONCE.cards, CardId("dig"): replace(line_of("dig", {"ore": 5}), stretch=OPENING, work_hh=(Case(ALWAYS, Fraction(2)),))})
"""`dig` brings ore too, for the two hours that its round takes."""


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


def test_a_card_waits_for_the_task_that_has_the_hands(town: Town) -> None:
    page = Page(town, 400)
    town.serve(catalogue=BY_HAND)
    page.done({"kind": "send", "card": "haul", "person_ids": []})
    haul = _card(page, "haul")
    assert haul["ready_at"] is not None and haul["opens_at"] is None
    assert _card(page, "rack")["opens_at"] == haul["ready_at"]
    assert _card(page, "dig")["opens_at"] == haul["ready_at"], "a line of the mix waits for the hands too"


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


def test_a_store_that_gathers_says_when_the_pile_and_it_will_hold_the_price(town: Town) -> None:
    page = Page(town, 99)
    town.serve(catalogue=ONCE)
    page.done({"kind": "set_queue", "queue": [{"kind": "tap", "card": "rack", "times": 1}]})

    when = _at(page, page.view["at"] + 60)["price"][0]["gathering"]["enough_at"]
    short = _at(page, when - 1)
    assert short["price"][0]["have_units"] < short["price"][0]["need_units"] and short["ready_at"] is None
    assert _at(page, when)["ready_at"] is not None, "it starts by itself as the two hold the price"


def test_nothing_is_said_of_when_it_gathers_enough_past_the_end_of_the_job_that_fills_it(town: Town) -> None:
    page = Page(town, 50)
    town.serve(catalogue=DUG)
    page.done({"kind": "set_queue", "queue": [{"kind": "tap", "card": "rack", "times": 1}, {"kind": "run", "card": "dig", "times": 1}]})
    short, ore = _at(page, page.view["at"] + 60), next(s for s in page.view["stores"] if s["store"] == "ore")
    assert page.view["days"][0]["job"] == "dig" and ore["rate_until"] is not None
    assert short["price"][0]["gathering"]["rate"] > 0 and short["price"][0]["gathering"]["enough_at"] is None
