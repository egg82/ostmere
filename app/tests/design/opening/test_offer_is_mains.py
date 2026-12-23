"""The question at the end of day_two.toml, and all that either answer opens, against main's file."""
import sys
from fractions import Fraction
from typing import Any

import pytest
from tests.design.opening.opening_sheets import Row, rows
from tests.design.opening.test_opening_is_mains import OPENING, camp_levels, main, old, said, words

sys.path.insert(0, str(OPENING.parents[3] / "tools" / "scene"))
from frame.grades import GRADES   # tools/scene, on the path from the line above

ANSWERS = ("go", "she_goes")
WALKS = {"go": "walk_ridge", "she_goes": "n1_walk_ridge"}


def one(kind: str, name: str) -> Row:
    (found,) = (r for r in rows(kind) if r["id"] == name)
    return found


def mains(answer: str) -> dict[str, Any]:
    (offer,) = main()[2]["offers"]
    return next(a for a in offer["answers"] if a["id"] == f"o_cart_{answer}")


def opened(answer: str, kind: str) -> list[str]:
    return [u["id"] for u in mains(answer)["outcome"]["unlocks"] if u["unlock_kind"] == kind]


def test_the_question_comes_with_mains_gate_and_words() -> None:
    (offer,), (row,) = main()[2]["offers"], rows("offers")
    opens = [f"done:{c['id']}" for c in old("cards") for u in c.get("finished", {}).get("unlocks", ()) if u["id"] == offer["gate"]["id"]]
    scene = one("beats", "offer_o_cart")
    assert [scene["when"]] == opens and row["when"] == "seen:offer_o_cart"
    assert said("offer_o_cart") == offer["line_keys"]
    assert said(f"card:{row['id']}") == [offer["text_key"]] and "told" not in row
    assert [f"o_cart_{a['id']}" for a in row["answers"]] == [a["id"] for a in offer["answers"]]
    assert row["left"] is None and "change" not in row and "again" not in row


@pytest.mark.parametrize("answer", ANSWERS)
def test_an_answer_says_and_opens_what_mains_does(answer: str) -> None:
    (row,), wanted = rows("offers"), mains(answer)
    given = next(a for a in row["answers"] if a["id"] == answer)
    assert (given["cost"], given["sets"]) == ({}, {row["id"]: answer})
    assert given["card"] == said(f"card:{row['id']}.{answer}") == [wanted["label_key"], wanted["cost_key"]]
    assert said(f"{row['id']}={answer}") == wanted["outcome"]["line_keys"]
    assert opened(answer, "card") == [WALKS[answer]] and opened(answer, "action") == ["walk_out"]
    assert one("play", WALKS[answer])["when"] == f"{row['id']}={answer}"
    assert f"{row['id']}={answer}" in one("play", "walk_out_opening")["when"].split(" | ")
    waits = {r["field"]: r["value"] for r in rows("owed") if (r["kind"], r["id"]) == ("offers", wanted["id"])}
    assert waits == {k: v for k, v in wanted["outcome"].items() if k == "queues"}, "only main's file checks read an answer's `promise`"


@pytest.mark.parametrize("answer", ANSWERS)
def test_whoever_goes_does_nothing_else_until_it_is_done(answer: str) -> None:
    """Main puts the player's walk before all their taps, and hers before all her orders."""
    walk, outcome = one("play", WALKS[answer]), mains(answer)["outcome"]
    if answer == "go":
        assert outcome["queues"] == [walk["id"]]
        assert walk["crew"] == {"kind": "player"} and Fraction(walk["inputs"]["own_days"]) > 0
    else:
        assert outcome["orders"] == [{"tap_card": walk["id"], "first": True}]
        assert walk["crew"] == {"kind": "crew", "of": "n1"} and "hours_out" in walk
    assert walk["stages"] == 1 and "again" not in walk


@pytest.mark.parametrize("answer", ANSWERS)
def test_an_answer_names_the_hours_its_walk_takes(answer: str) -> None:
    """At the pace the lane has by then: the card that brings the question quickens it."""
    card = next(c for c in old("cards") if c["id"] == WALKS[answer])
    (quicker,) = (m for c in old("cards") for m in c.get("finished", {}).get("modifiers", ()) if (m["target"], m["id"]) == ("lane", "n1"))
    pace = Fraction(quicker["amount_bp"], 10000) if card.get("lane") == "n1" else 1
    assert one("play", card["id"])["hours_out"] * 3600 == Fraction(card["work_s"]) / pace
    key = mains(answer)["cost_key"]
    asked = one("lines", key)["fills"]["d"]["from"]
    assert words()[key].count("{") == 1
    assert [r["source"] for r in rows("sums") if r["from"] == asked] == [f"there:{card['id']}"]


@pytest.mark.parametrize("answer", ANSWERS)
def test_the_opening_ends_as_its_own_walk_does(answer: str) -> None:
    trigger = next(t for t in old("triggers") if any(r["id"] == f"o_cart_{answer}" for r in t.get("requires", ())))
    (filled,) = {s["store"] for c in old("cards") if c["id"] in WALKS.values() for s in c["outcome"]["stores"]}
    assert (trigger["when"]["id"], trigger["when"]["value"]) == (filled, 1)
    row = one("beats", trigger["id"])
    either, _, mine = row["when"].rpartition(" & ")
    assert set(either.strip("()").split(" | ")) == {f"done:{w}" for w in WALKS.values()} and mine == f"o_cart_opening={answer}"
    assert row["sets"] == {main()[2]["end_feature"]: True}
    assert not [b["id"] for b in rows("beats") if b["sets"] and b["id"] not in ("t_b4_went", "t_b4_she_went")]


def test_nobody_has_to_be_in_town_for_what_comes_on_the_walk() -> None:
    """One record serves both answers, and in one of them the player is away."""
    on_the_way = [t["id"] for t in old("triggers") if t["when"]["id"] == "walk_out"]
    levels = [f"camp_{n}" for n, _ in enumerate(camp_levels(), 1) if n >= 5]
    assert len(on_the_way) == 4 and len(levels) == 4
    assert {r["id"] for r in rows("beats") if r["who"] == []} == {*on_the_way, *levels}


def test_a_scene_that_changes_the_light_has_the_light_of_mains_picture() -> None:
    names = {"dusk": "dusk", "night": "night", "warm": "morning"}
    shown = {g["when"]: next(name for old_name, name in names.items() if all(GRADES[old_name][k] == g[k] for k in ("filter", "overlay")))
             for g in GRADES.values() if g["when"] in {f"feature:{f['id']}" for f in main()[2]["features"]}}
    changes = {t["id"]: shown[f"feature:{u['id']}"] for t in main()[2]["triggers"] for u in t["outcome"].get("unlocks", ())
               if u["unlock_kind"] == "feature" and f"feature:{u['id']}" in shown}
    assert len(changes) == 3
    assert {i: one("beats", i)["light"] for i in changes} == changes


def test_the_place_of_the_walk_waits_whole() -> None:
    assert [r["value"] for r in rows("owed") if r["kind"] == "places"] == main()[2]["places"]
