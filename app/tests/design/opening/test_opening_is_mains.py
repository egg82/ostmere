"""Up to H1, the opening's sheets against the three rule files of the old game: every word, cost and time, whole and in order."""
import json
import tomllib
from fractions import Fraction
from functools import cache
from pathlib import Path
from typing import Any

import pytest
from tests.design.opening.opening_sheets import OPENING, Row, rows

RULES = Path(__file__).resolve().parents[3] / "ashfall_app" / "rules"
FILES = ("opening.toml", "days/week_one/day_one.toml", "days/week_one/day_two.toml")
BY_H1 = {"cards": {"cook_roots", "weave_wattle", "screen_fire"}, "triggers": {"t_cook", "t_night", "t_screen_open"},
         "stores": {"wattle", "wire", "tinder_fungus", "night"}, "standing": {"night"}, "aims": {"aim_night"}}
"""What day_one.toml opens no later than H1. The recorded play says so: tests/game/opening."""
CARRIED = {"cards": {"id", "label_key", "stage_key", "upside_key", "work_s", "cap", "inputs", "requires", "line_keys", "outcome",
                     "finished", "skill", "xp_per_hour"},
           "triggers": {"id", "when", "requires", "outcome"}, "chips": {"id", "when", "on_line_key"},
           "stores": {"id", "cap_items", "label_key", "clock"}, "standing": {"id", "costs", "makes", "label_key"},
           "subjects": {"id", "source", "first"}, "aims": {"id", "text_key", "after"}, "skills": {"id", "label_key"},
           "features": {"id"}}
"""The fields a sheet's record says. Any other field of a record has a row in owed.jsonl."""

NEEDS = {("chips", "cold", "effects"), ("chips", "hungry", "effects"), ("chips", "tired", "effects"), ("stores", "fullness", "initial_items"),
         ("stores", "energy", "initial_items"), ("cards", "rest", "makes"), ("cards", "make_stool", "modifiers"), ("cards", "roast_roots", "outcome"),
         ("cards", "roast_roots", "modifiers"), ("cards", "cook_roots", "outcome"), ("cards", "screen_fire", "modifiers")}
"""What the needs' records say, which test_needs_are_mains.py holds to main's."""


@cache
def main() -> tuple[dict[str, Any], ...]:
    return tuple(tomllib.loads((RULES / name).read_text(encoding="utf-8")) for name in FILES)


def old(kind: str) -> list[Row]:
    return [*main()[0][kind], *(r for r in main()[1].get(kind, ()) if r["id"] in BY_H1.get(kind, ()))]


def words() -> dict[str, str]:
    return {key: text for part in main() for key, text in part["text"].items()}


def by_source(kind: str, key: str, name: str) -> dict[str, Row]:
    """A sheet's records by the id main has, which `source` or `serves` names."""
    return {r[key].rpartition(" ")[2]: r for r in rows(kind) if f" {name} " in r[key]}


def items(listed: list[Row]) -> dict[str, int]:
    return {s["store"]: s["items"] for s in listed}


def owed() -> set[tuple[str, str, str]]:
    return {(r["kind"], r["id"], r["field"]) for r in rows("owed")}


def test_every_line_has_mains_words() -> None:
    texts = words()
    assert len(rows("lines")) > 60
    for line in rows("lines"):
        assert line["text"] == texts[line["from"].removeprefix("old:")], line["id"]
    for word in rows("ui-words"):
        assert word["text"] == texts[word["from"].partition("#")[2]], word["id"]


def test_cards_stand_in_order_with_their_times_and_costs() -> None:
    sheet = by_source("play", "source", "cards")
    assert list(sheet) == [c["id"] for c in old("cards")]
    for card in old("cards"):
        row = sheet[card["id"]]
        assert Fraction(row["work_hh"]) * 3600 == card["work_s"], card["id"]
        assert (row["stages"], row["skill"]) == (card.get("cap"), card.get("skill")), card["id"]
        assert ("again" in row) == ("cap" not in card), card["id"]
        cost = items(card.get("inputs", []))
        if row.get("kind") == "standing":
            assert {t["what"]: t["amount"] for t in row["takes"]} == cost, card["id"]
            made = items(card["outcome"]["stores"]) | {"camp": card["work_s"]}
            assert row["brings"] == made
            assert {m["what"]: Fraction(m["amount"]) * card["work_s"] / 3600 for m in row["makes"]} == made, card["id"]
        else:
            last: dict[str, int] = row["inputs"][-1]["inputs"] if row["pays"] else row["inputs"]
            assert last == cost, card["id"]


def test_what_a_level_of_the_camp_does_to_the_rack() -> None:
    level, row = main()[0]["camp"]["levels"][0], by_source("play", "source", "cards")["lay_to_dry"]
    assert [c["inputs"] for c in row["inputs"]] == [{"damp_wood": level["pays_to"]}, {"damp_wood": level["pays_from"]}]
    assert [(p["what"], p["amount"]) for p in row["pays"]] == [("dry_wood", level["pays_to"]), ("dry_wood", level["pays_from"])]
    made = items(next(c for c in old("cards") if c["id"] == "lay_to_dry")["outcome"]["stores"])
    assert made == {"dry_wood": level["pays_from"]}


def camp_cap() -> int:
    """Under the first level that something lifts, whatever `cap_items` says: rules/expand/camp_convert.py."""
    levels = [n for d in main() for n in (*d.get("camp", {}).get("levels", ()), *d.get("camp_levels", ()))]
    return min(n["at_items"] for n in levels if n.get("held") and n.get("lifted_by")) - 1


def test_each_second_of_work_by_hand_fills_the_camp_by_one() -> None:
    """A card with a lane of its own fills nothing; a mix share pays by `makes`, any other card while it is worked."""
    running = {r["state"]: r["of"] for r in rows("thresholds") if r["measures"] == "running"}
    worked = {running[r["when"]]: r["acts"] for r in rows("rates") if r["id"].startswith("camp_") and r["acts"]["on"] == "store"}
    shared = {r["id"]: {m["what"]: m["amount"] for m in r["makes"]} for r in rows("play") if r.get("kind") == "standing"}
    names = {card["id"]: by_source("play", "source", "cards")[card["id"]]["id"] for card in old("cards")}
    assert set(worked) | set(shared) == {names[c["id"]] for c in old("cards") if "lane" not in c}
    assert not set(worked) & set(shared)
    pace = main()[0]["camp"]["items_per_hour"]
    amounts = {r["amount"] for r in rows("rates") if r["acts"]["of"] == "camp" and r["acts"]["on"] == "store"}
    assert amounts | {m["camp"] for m in shared.values()} == {pace}
    assert all((a["of"], a["op"], a["per"]) == ("camp", "add", "hour") for a in worked.values())
    assert all(next(iter(m)) != "camp" for m in shared.values()), "a full first store stops a card that takes something"


def test_clocks_take_mains_time() -> None:
    clocks = {r["id"]: r for r in rows("play") if r.get("passes") and "again" not in r}
    caps = {s["id"]: s["cap_items"] for s in old("stores") if "clock" in s}
    fills = {r["id"]: r["makes"][0]["items_per_hour"] for r in old("standing") if r["id"] in caps}
    assert {i: (r["stages"], 1 / Fraction(r["work_hh"])) for i, r in clocks.items()} == {i: (caps[i], fills[i]) for i in caps}


def test_a_level_of_a_skill_takes_mains_work() -> None:
    curve, paces = main()[0]["curve_items"], {c["skill"]: c["xp_per_hour"] for c in old("cards") if "xp_per_hour" in c}
    tops = [r for r in rows("rates") if r["acts"]["on"] == "top"]
    assert len(tops) == len(curve) * len(paces)
    for skill, pace in paces.items():
        hours = [Fraction(r["sized_hh"]) for r in tops if r["acts"]["of"] == skill]
        assert [sum(hours[:n + 1]) * pace for n in range(len(hours))] == curve, skill


def said(where: str) -> list[str]:
    here = sorted((r for r in rows("lines") if r["in"] == where), key=lambda r: r["seq"])
    return [r["from"].removeprefix("old:") for r in here]


def test_a_card_says_its_lines_in_order() -> None:
    for card in old("cards"):
        name = by_source("play", "source", "cards")[card["id"]]["id"]
        stages = [[key] for key in card.get("line_keys", ())]
        if stages:
            stages[-1] += card.get("finished", {}).get("line_keys", [])
        assert [said(f"{name}@{n}") for n in range(1, len(stages) + 1)] == stages, card["id"]
        label = [card[k] for k in ("label_key", "stage_key", "upside_key") if k in card and ("cards", card["id"], k) not in owed()]
        assert said(f"card:{name}") == label, card["id"]


def test_a_trigger_gives_and_says_what_it_did() -> None:
    sheet = by_source("beats", "serves", "triggers")
    chips = {c["when"]["id"]: c["on_line_key"] for c in main()[0]["chips"] if "on_line_key" in c}
    spoken = [t for t in old("triggers") if t["id"] in sheet]
    assert list(sheet) == [t["id"] for t in spoken]
    assert {t["id"] for t in old("triggers")} - set(sheet) == {"t_evening", "t_night", "t_screen_open"}
    for trigger in spoken:
        outcome, name = trigger["outcome"], trigger["id"]
        assert {g["what"]: g["amount"] for g in sheet[name].get("gives", ())} == items(outcome.get("stores", [])), name
        felt = [chips[trigger["when"]["id"]]] if trigger["when"]["id"] in chips else []
        assert said(name) == [*outcome.get("line_keys", ()), *felt], name


def test_levels_are_mains() -> None:
    levels = {r["state"]: r for r in rows("thresholds")}
    for chip in main()[0]["chips"]:
        row, when = levels[chip["id"]], chip["when"]
        assert (row["of"], row["set"], row["level"], row["ends"]) == (when["id"], when["test"], when["value"], when["release"])
    for n, level in enumerate(main()[0]["camp"]["levels"][:2], 1):
        assert levels[f"camp_level_{n}"]["level"] == level["at_items"]
        assert said(f"camp_{n}") == level["line_keys"]
    asked = [t for r in (*old("cards"), *old("triggers")) for t in (r.get("when"), *r.get("requires", ()))
             if t and t["subject_kind"] in ("skill_level", "running")]
    assert asked
    for t in asked:
        assert any((r["of"], r["set"], r["level"]) == (t["id"], t["test"], t["value"]) for r in levels.values()), t


def test_stores_and_what_burns() -> None:
    caps = {r["acts"]["of"]: r["amount"] for r in rows("rates") if r["acts"]["on"] == "cap" and r["acts"]["op"] == "set"}
    held = {s["id"]: s["cap_items"] for s in old("stores")}
    assert len(caps) == 13
    assert caps == {i: held[i] for i in caps} | {"camp": camp_cap()}
    more = {r["acts"]["of"]: r["amount"] * 10000 for r in rows("rates") if r["acts"]["on"] == "cap" and r["acts"]["op"] == "times"}
    assert more == {m["id"]: m["amount_bp"] for m in main()[0]["camp"]["levels"][1]["modifiers"]}
    burnt = {(r["acts"]["of"], r["amount"]) for r in rows("rates") if r["acts"]["on"] == "need" and r["acts"]["op"] == "add"}
    assert burnt == {(c["store"], c["items_per_hour"]) for r in old("standing") for c in r.get("costs", ()) if c["store"] in caps}


@pytest.mark.parametrize("kind", CARRIED)
def test_no_field_is_left_out_unsaid(kind: str) -> None:
    assert old(kind) if kind != "skills" else main()[0][kind]
    missing = [(kind, r["id"], field) for r in old(kind) for field in r
               if field not in CARRIED[kind] and (kind, r["id"], field) not in owed() | NEEDS]
    assert not missing


def test_it_ends_on_mains_last_record() -> None:
    assert main()[2]["end_feature"] == json.loads((OPENING / "stretch.json").read_text(encoding="utf-8"))["ends"]
