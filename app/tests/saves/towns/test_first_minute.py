"""The first minute of a real new save over HTTP and a real Postgres, on the real sheets: what is up, and that what ends is told once."""
from dataclasses import replace
from typing import Any

import pytest
from sqlalchemy import update

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.db.tables import towns
from ashfall_app.design.ids import OPENING
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.save import encode
from tests.saves.towns.conftest import Town
from tests.story.conftest import made

__all__ = ["made"]


def _begun(town: Town, made: Catalogue) -> dict[str, Any]:
    town.serve(catalogue=made)
    r = town.post("", {"second_of_day": 61200})
    assert r.status_code == 200, r.text
    return r.json()["view"]


def test_a_new_save_opens_on_the_openings_first_screen_and_nothing_of_the_next_stretch(town: Town, made: Catalogue):
    v = _begun(town, made)
    assert [c["card"] for c in v["cards"]] == ["stand_up"]
    assert v["cards"][0]["one_tap"] == "start" and v["goal"]["text"]
    assert {made.cards[c["card"]].stretch for c in v["cards"]} == {OPENING}
    assert [s["screen"] for s in v["screens"]] == ["work", "town", "book"]
    for later in ("stores", "skills", "people", "questions", "notes", "talk", "orders", "mixes", "needs", "home", "landings", "roads"):
        assert v[later] == [], later
    assert (v["scene"], v["bill"], v["camp"], v["season"], v["felt"]) == (None, None, None, None, [])


def test_a_job_that_ends_while_the_page_is_open_is_told_once_however_often_it_reads(town: Town, made: Catalogue):
    v = _begun(town, made)
    for stage in (1, 2):
        v = town.act({"kind": "send", "card": "stand_up", "person_ids": []}, v["actions"])["view"]
        town.game.clock.tick(4)
        for _ in range(2):
            v = town.open(arriving=False)["view"]
            assert [e["card"] for e in v["ended"]] == ["stand_up"] * stage
            assert [x["line"] for e in v["ended"] for x in e["lines"]] == ["l_up_1", "l_up_2"][:stage]


def test_a_new_save_begins_fed_and_rested_as_mains_does(town: Town, made: Catalogue):
    """Main's recording (tests/game/opening/plays.jsonl) has t_hungry at 420 and t_tired at 452."""
    _begun(town, made)
    came: dict[int, list[str]] = {}
    for at, wait in ((0, 0), (419, 419), (420, 1), (451, 31), (452, 1)):
        town.game.clock.tick(wait)
        town.open(arriving=False)
        came[at] = sorted(town.save().story.seen)
    assert came == {0: [], 419: [], 420: ["t_hungry"], 451: ["t_hungry"], 452: ["t_hungry", "t_tired"]}


def test_work_of_the_opening_is_new_until_it_is_looked_at_wherever_its_place_is(town: Town, made: Catalogue):
    v = _begun(town, made)
    save = town.save()
    stood = replace(save, economy=replace(save.economy, cards={**save.economy.cards, CardId("stand_up"): CardState(stage=3)}))
    with town.engine.begin() as conn:
        conn.execute(update(towns).values(state=encode(stood)))
    for card, seconds in (("look_around", 5), ("search_coat", 4)):
        v = town.act({"kind": "send", "card": card, "person_ids": []}, v["actions"])["view"]
        town.game.clock.tick(seconds)
    v = town.open(arriving=False)["view"]
    wood = next(c for c in v["cards"] if c["card"] == "gather_wood")
    assert (wood["group"], wood["changes"]) == (None, ["first_shown"])
    looked = town.post("/look", {"card_ids": ["gather_wood", "scavenge_opening"], "question_ids": [], "page_ids": [], "note_ids": [], "other_ids": [], "talk_ids": []})
    assert looked.status_code == 204, looked.text
    v = town.open(arriving=False)["view"]
    assert {c["card"]: c["changes"] for c in v["cards"]} == {"gather_wood": [], "scavenge_opening": []}


def test_the_page_is_sent_through_a_rest_that_fills_the_need_before_it_ends(town: Town, made: Catalogue):
    """The need is no store to the player, so it has no name and no waste to tell."""
    _begun(town, made)
    town.game.clock.tick(452)
    v = town.open(arriving=False)["view"]
    while v["scene"]:
        v = town.act({"kind": "scene_shown", "scene_id": v["scene"]["scene_id"]}, v["actions"])["view"]
    for wait in (0, 1):   # the second begins rested, and is full before it ends
        v = town.act({"kind": "send", "card": "rest", "person_ids": []}, v["actions"])["view"]
        ends = next(c for c in v["cards"] if c["card"] == "rest")["ready_at"]
        town.game.clock.tick(ends - v["at"] - wait)
        v = town.open(arriving=False)["view"]
    assert ends > v["at"] and all(d["full"] == [] for d in v["days"])


def _waits_on(shape: str, store: str) -> dict[str, Any]:
    if shape == "rule":
        level = {"kind": "store", "store": store, "over": False, "comes_on": {"kind": "units", "units": 1}, "lets_go": {"kind": "units", "units": 2}}
        return {"kind": "set_rules", "owner": "player", "rules": [{"kind": "mix", "when": level, "mix": "mine"}]}
    until = {"kind": "store", "store": store, "level_units": 1} if shape == "level" else {"kind": "share", "store": store, "share": 5000}
    return {"kind": "set_queue", "queue": [{"kind": "mix", "mix": "mine", "until": until}]}


@pytest.mark.parametrize("shape", ["rule", "level", "share"])
def test_a_needs_own_level_is_nothing_a_rule_or_a_mix_can_wait_on(town: Town, made: Catalogue, shape: str):
    """Only a store on screen can be picked (SC75), and a need is no store to the player: the view would have no name for it."""
    v = _begun(town, made)
    v = town.act({"kind": "save_mix", "mix": "mine", "name": "Mine", "parts": []}, v["actions"])["view"]
    assert made.needs
    for need in made.needs:
        r = town.post("/act", {"after": v["actions"], "action": _waits_on(shape, need.store)})
        assert (r.status_code, r.json().get("kind"), r.json().get("why")) == (200, "refused", "bad_shape"), (need.store, shape, r.text[:300])
    assert town.open(arriving=False)["view"]["days"][0]["rules"] == []
