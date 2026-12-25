"""What the player's own mix would run to, and when, asked of the preview: a mix goes in the queue with one of these to end it (SC22), as
today's page has it. `dig` brings a stone an hour, `slab` asks for ten, others bring some
of each whatever the hands do, and nothing brings gems."""
from dataclasses import replace
from fractions import Fraction
from typing import Any

from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.engine.core.ids import CardId, SkillId, StoreId
from tests.economy.cardlife.test_odds_points import LIFT
from tests.saves.towns.conftest import Town
from tests.saves.towns.test_queue_rules_http import LOW, QUEUE_GAME, SKILL, Page
from tests.story.small import line

STONE = 3_600_000
SLAB = replace(QUEUE_GAME.cards[CardId("rack")], id=CardId("slab"), inputs=(Case(ALWAYS, {StoreId("stone"): Fraction(10)}),))
NAMED = line("name_slab", "card:slab")
GOALS_GAME = replace(QUEUE_GAME, cards={**QUEUE_GAME.cards, SLAB.id: SLAB}, lines={**QUEUE_GAME.lines, "card:slab": (NAMED,)},
                     line_ids=QUEUE_GAME.line_ids | {NAMED.id})
DIGS: dict[str, Any] = {"kind": "save_mix", "mix": "digs", "name": "Digs", "parts": [{"kind": "card", "card": "dig", "share": 10_000}]}
RESTS: dict[str, Any] = {"kind": "save_mix", "mix": "rests", "name": "Rests", "parts": []}


def _page(town: Town) -> Page:
    page = Page(town)
    town.serve(catalogue=GOALS_GAME)
    page.done(DIGS, RESTS, {"kind": "run_mix", "owner": "player", "mix": "rests"})
    return page


def _goals(page: Page, mix: str) -> list[dict[str, Any]]:
    r = page.town.post("/preview", {"after": page.view["actions"], "trying": [{"kind": "run_mix", "owner": "player", "mix": mix}]})
    assert r.status_code == 200, r.text
    assert r.json()["kind"] == "preview", r.text
    return r.json()["goals"]


def _until(goal: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in goal["until"].items() if k != "name"}


def test_a_mix_is_offered_the_level_a_card_asks_for_with_the_second_it_lands(town: Town) -> None:
    page = _page(town)
    level = next(g for g in _goals(page, "digs") if g["until"]["kind"] == "store" and g["until"]["store"] == "stone")
    assert level["until"] == {"kind": "store", "store": "stone", "name": "the stone", "level_units": 10 * STONE}
    page.done({"kind": "set_queue", "queue": [{"kind": "mix", "mix": "digs", "until": _until(level)}]})
    page.town.game.clock.tick(level["lands_at"] - page.view["at"] - 1)
    assert len(page.town.open()["view"]["queued"]) == 1
    page.town.game.clock.tick(1)
    assert page.town.open()["view"]["queued"] == []


def test_the_same_goal_lands_later_under_a_mix_that_does_nothing_for_it(town: Town) -> None:
    page = _page(town)
    digs, rests = ({str(_until(g)): g["lands_at"] for g in _goals(page, mix)} for mix in ("digs", "rests"))
    stone = [until for until in digs if "'stone'" in until]
    assert stone and all(digs[until] < rests[until] for until in stone)


def test_a_store_that_rises_has_its_shares_and_one_that_does_not_rise_is_not_there(town: Town) -> None:
    goals = _goals(_page(town), "digs")
    assert {g["until"]["store"] for g in goals if g["until"]["kind"] != "skill"} == {"ore", "stone"}
    shares = [g for g in goals if g["until"]["kind"] == "share" and g["until"]["store"] == "stone"]
    assert [g["until"]["share"] for g in shares] == [2_500, 5_000, 7_500, 10_000]
    assert sorted(g["lands_at"] for g in shares) == [g["lands_at"] for g in shares]


def test_a_skill_that_the_mix_teaches_has_its_next_level(town: Town) -> None:
    page = _page(town)
    dig = replace(GOALS_GAME.cards[CardId("dig")], skill=(Case(ALWAYS, SkillId(SKILL)),))
    lifts = {**GOALS_GAME.effects, LIFT.id: replace(LIFT, when=ALWAYS)}
    town.serve(catalogue=replace(GOALS_GAME, cards={**GOALS_GAME.cards, dig.id: dig}, effects=lifts))
    page.done(RESTS)
    levels = [g for g in _goals(page, "digs") if g["until"]["kind"] == "skill"]
    assert [(g["until"]["skill"], g["until"]["name"], g["until"]["level"]) for g in levels] == [(SKILL, f"the {SKILL}", 2)]
    page.done({"kind": "set_queue", "queue": [{"kind": "mix", "mix": "digs", "until": _until(levels[0])}]})
    page.town.game.clock.tick(levels[0]["lands_at"] - page.view["at"] - 1)
    assert len(page.town.open()["view"]["queued"]) == 1
    page.town.game.clock.tick(1)
    assert page.town.open()["view"]["queued"] == []


def test_a_rule_and_the_queue_over_the_mix_change_nothing_of_what_it_would_run_to(town: Town) -> None:
    page = _page(town)
    alone = _goals(page, "digs")
    assert alone
    high = {**LOW, "comes_on": {"kind": "units", "units": 12 * STONE}, "lets_go": {"kind": "units", "units": 13 * STONE}, "store": "stone"}
    page.done({"kind": "set_rules", "owner": "player", "rules": [{"kind": "mix", "when": high, "mix": "rests"}]},
              {"kind": "set_queue", "queue": [{"kind": "mix", "mix": "rests", "until": {"kind": "store", "store": "stone", "level_units": 9 * STONE}}]})
    assert _goals(page, "digs") == alone


def _skills(page: Page, trying: dict[str, Any]) -> list[dict[str, Any]]:
    r = page.town.post("/preview", {"after": page.view["actions"], "trying": [trying]})
    assert r.status_code == 200, r.text
    assert r.json()["kind"] == "preview", r.text
    return r.json()["skill_levels"]


def _teaching(town: Town, **dig: Any) -> Page:
    """`dig` teaches a skill; the player rests."""
    page = _page(town)
    taught = replace(GOALS_GAME.cards[CardId("dig")], skill=(Case(ALWAYS, SkillId(SKILL)),), **dig)
    lifts = {**GOALS_GAME.effects, LIFT.id: replace(LIFT, when=ALWAYS)}
    town.serve(catalogue=replace(GOALS_GAME, cards={**GOALS_GAME.cards, taught.id: taught}, effects=lifts))
    page.done(RESTS)
    return page


def _runs(mix: str) -> dict[str, Any]:
    return {"kind": "run_mix", "owner": "player", "mix": mix}


def _digs(share: int) -> dict[str, Any]:
    return {**DIGS, "parts": [{"kind": "card", "card": "dig", "share": share}]}


def test_a_skill_has_its_next_level_as_things_stand_beside_as_edited(town: Town) -> None:
    page = _teaching(town)
    [started] = _skills(page, _runs("digs"))
    assert (started["skill"], started["name"], started["level"], started["now_at"]) == (SKILL, f"the {SKILL}", 2, None)
    assert started["then_at"] > page.view["at"]
    page.done(_runs("digs"))
    [stopped] = _skills(page, _runs("rests"))
    assert stopped["then_at"] is None and stopped["now_at"] > page.view["at"]
    [slower] = _skills(page, _digs(5_000))
    assert slower["then_at"] > slower["now_at"] == stopped["now_at"]


def test_a_skill_that_neither_raises_has_no_line(town: Town) -> None:
    assert _skills(_teaching(town), _digs(5_000)) == []


def test_a_mix_the_queue_takes_none_of_still_has_its_skills(town: Town) -> None:
    page = _teaching(town, stretch="later")
    assert _goals(page, "digs") == []
    [skill] = _skills(page, _runs("digs"))
    assert skill["then_at"] > page.view["at"]
