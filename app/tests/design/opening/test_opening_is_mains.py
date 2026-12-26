"""The opening's sheets against the three rule files of the old game: every word, cost and time, whole and in order."""
import json
import re
import tomllib
from fractions import Fraction
from functools import cache
from pathlib import Path
from typing import Any

import pytest
from tests.design.opening.opening_sheets import NEW_NAMES, OPENING, Row, rows
from tests.design.opening.rewritten import CUT, GOES, REWRITTEN, capitals

RULES = Path(__file__).resolve().parents[3] / "ashfall_app" / "rules"
FILES = ("opening.toml", "days/week_one/day_one.toml", "days/week_one/day_two.toml")
CARRIED = {"cards": {"id", "label_key", "stage_key", "upside_key", "work_s", "cap", "inputs", "requires", "line_keys", "outcome",
                     "finished", "skill", "xp_per_hour", "lane", "glows"},
           "triggers": {"id", "when", "requires", "outcome"}, "chips": {"id", "when", "on_line_key", "label_key", "cost_key", "tone"},
           "stores": {"id", "cap_items", "label_key", "clock", "opens"}, "standing": {"id", "costs", "makes", "label_key"},
           "subjects": {"id", "source", "first"}, "aims": {"id", "text_key", "after"}, "skills": {"id", "label_key", "opens"},
           "features": {"id"}}
"""The fields a sheet's record says. Any other field of a record has a row in owed.jsonl."""
UNREAD = {"cards": {"only_player"}, "features": {"label_key"}}
"""What the new page has no use for: only main's file checks read the first, and the page has its own word for the second."""

NEEDS = {("chips", "cold", "effects"), ("chips", "hungry", "effects"), ("chips", "tired", "effects"), ("stores", "fullness", "initial_items"),
         ("stores", "energy", "initial_items"), ("cards", "rest", "makes"), ("cards", "make_stool", "modifiers"), ("cards", "roast_roots", "outcome"),
         ("cards", "roast_roots", "modifiers"), ("cards", "cook_roots", "outcome"), ("cards", "screen_fire", "modifiers"),
         ("cards", "raised_bed", "modifiers"), ("cards", "build_lean_to", "modifiers")}
"""What the needs' records say, which test_needs_are_mains.py holds to main's."""


@cache
def main() -> tuple[dict[str, Any], ...]:
    return tuple(tomllib.loads((RULES / name).read_text(encoding="utf-8")) for name in FILES)


def old(kind: str) -> list[Row]:
    return [r for d in main() for r in d.get(kind, ())]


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
    ids = {line["id"] for line in rows("lines")}
    assert REWRITTEN <= ids and not CUT & ids
    for line in rows("lines"):
        if line["id"] in REWRITTEN:
            assert line["text"] != texts.get(line["from"].removeprefix("old:")), line["id"]
            continue
        if line["from"] == "new":
            assert line["in"] == "screen", line["id"]   # main had no note beside a thing to take these from (567)
            continue
        assert line["text"] == capitals(texts[line["from"].removeprefix("old:")]), line["id"]
    ours = [w for w in rows("ui-words") if w["from"] == "new"]
    assert [(w["kind"], w["id"]) for w in ours] == [("need_out", "cold")]   # main said nothing of a fire that is out (663)
    for word in (w for w in rows("ui-words") if w not in ours):
        many = word.get("plural", word["text"])   # main's word is the one said of any number but one
        assert many == texts[word["from"].partition("#")[2]], word["id"]


def test_cards_stand_in_order_with_their_times_and_costs() -> None:
    sheet = by_source("play", "source", "cards")
    assert list(sheet) == [c["id"] for c in old("cards")]
    for card in old("cards"):
        row = sheet[card["id"]]
        last: dict[str, Any] = dict(row["inputs"][-1]["inputs"] if card["id"] == "lay_to_dry" else row["inputs"])
        whole_day = Fraction(last.pop("own_days", 0))
        assert (Fraction(row["work_hh"]) + 24 * whole_day) * 3600 == card["work_s"], card["id"]
        by_itself = ("cards", card["id"], "skill") in owed()
        assert (row["stages"], row["skill"]) == (card.get("cap"), None if by_itself else card.get("skill")), card["id"]
        assert row.get("again") == (None if card.get("cap") == 1 else "tap"), card["id"]
        cost = items(card.get("inputs", []))
        if row.get("kind") == "standing":
            assert {t["what"]: t["amount"] for t in row["takes"]} == cost, card["id"]
            made = items(card["outcome"]["stores"])
            assert row["crew"] == ({"kind": "crew", "of": "n1"} if card.get("lane") == "n1" else {"kind": "anyone"}), card["id"]
            assert row["brings"] == made
            assert {m["what"]: Fraction(m["amount"]) * card["work_s"] / 3600 for m in row["makes"]} == made, card["id"]
        else:
            assert last == cost, card["id"]


def test_the_cards_that_glow_are_mains() -> None:
    marked = [c["id"] for c in old("cards") if c.get("glows")]
    assert len(marked) == 3
    assert [r["id"] for r in rows("play") if r.get("glows")] == marked


def camp_levels() -> list[dict[str, Any]]:
    """In order; a held level gives way to the later file's at the same mark."""
    found = {n["at_items"]: n for d in main() for n in (*d.get("camp", {}).get("levels", ()), *d.get("camp_levels", ()))}
    return [n for _, n in sorted(found.items())]


def test_what_a_level_of_the_camp_does_to_the_rack() -> None:
    row = by_source("play", "source", "cards")["lay_to_dry"]
    levels = [(n, v) for n, v in enumerate(camp_levels(), 1) if {m["id"] for m in v["modifiers"]} == {"lay_to_dry"}]
    assert len(levels) == 3
    names = [f"camp_level_{n}" for n, _ in reversed(levels)]
    amounts = [*(v["pays_to"] for _, v in reversed(levels)), levels[0][1]["pays_from"]]
    assert [v["pays_from"] for _, v in reversed(levels)] == amounts[1:]
    assert [(c["when"], c["inputs"]) for c in row["inputs"]] == [
        (w, {"damp_wood": n}) for w, n in zip((*names, "always"), amounts, strict=True)]
    assert [(p["when"], p["what"], p["amount"]) for p in row["pays"]] == [
        (w, "dry_wood", n) for w, n in zip((names[0], *(f"{low} & !{high}" for high, low in zip(names, names[1:], strict=False)), f"!{names[-1]}"), amounts, strict=True)]
    made = items(next(c for c in old("cards") if c["id"] == "lay_to_dry")["outcome"]["stores"])
    assert made == {"dry_wood": amounts[-1]}


def camp_cap() -> int:
    """Under the first level that something lifts, whatever `cap_items` says: rules/expand/camp_convert.py."""
    levels = [n for d in main() for n in (*d.get("camp", {}).get("levels", ()), *d.get("camp_levels", ()))]
    return min(n["at_items"] for n in levels if n.get("held") and n.get("lifted_by")) - 1


def test_each_second_of_work_by_hand_fills_the_camp_by_one() -> None:
    """A card with a lane of its own fills nothing, but for the one lane that is ruled; any other card, a line of
    the mix too, pays by the hands on it (ruling 520). The one that takes hours of the player's whole share has no hands of its own, and pays while it runs."""
    running = {r["state"]: r["of"] for r in rows("thresholds") if r["measures"] == "running"}
    fills = [r for r in rows("rates") if r["id"].startswith("camp_") and r["acts"]["on"] == "store"]
    by_hand = {r["acts"]["for"]: r for r in fills if r["acts"]["per"] == "hand_hour"}
    by_clock = {running[r["when"]]: r for r in fills if r["acts"]["per"] == "hour"}
    assert len(by_hand) + len(by_clock) == len(fills) and {r["when"] for r in by_hand.values()} == {"always"}
    assert set(by_clock) == {r["id"] for r in rows("play") if "own_days" in r["inputs"]}
    worked = {**by_hand, **by_clock}
    lines = {r["id"]: {m["what"] for m in r["makes"]} for r in rows("play") if r.get("kind") == "standing"}
    assert set(lines) <= set(by_hand) and not any("camp" in made for made in lines.values())
    ruled = {lane["id"] for lane in main()[2]["lanes"] if lane.get("ruled")}
    names = {card["id"]: by_source("play", "source", "cards")[card["id"]]["id"] for card in old("cards")}
    assert set(worked) - {"n1_weave_wattle"} == {names[c["id"]] for c in old("cards") if c.get("lane") in (None, *ruled)}
    pace = main()[0]["camp"]["items_per_hour"]
    amounts = {r["amount"] for r in rows("rates") if r["acts"]["of"] == "camp" and r["acts"]["on"] == "store"}
    assert amounts == {pace}
    assert all((r["acts"]["of"], r["acts"]["op"]) == ("camp", "add") for r in worked.values())


def clock_stores() -> dict[str, int]:
    """Main marks some as clocks. The others are filled by an action of the same name."""
    by_itself = {r["id"] for r in old("standing") if [m["store"] for m in r.get("makes", ())] == [r["id"]]}
    return {s["id"]: s["cap_items"] for s in old("stores") if "clock" in s or s["id"] in by_itself}


def test_clocks_take_mains_time() -> None:
    clocks = {r["id"]: r for r in rows("play") if r.get("passes") and "again" not in r}
    caps = clock_stores()
    assert len(caps) == 5
    fills = {r["id"]: r["makes"][0]["items_per_hour"] for r in old("standing") if r["id"] in caps}
    falls = {s["id"]: s["initial_items"] for s in old("stores") if "initial_items" in s and s["id"] in clocks}
    assert len(falls) == 1
    caps |= falls
    fills |= {c["store"]: c["items_per_hour"] for r in old("standing") for c in r.get("costs", ()) if c["store"] in falls}
    assert {i: (r["stages"], 1 / Fraction(r["work_hh"])) for i, r in clocks.items()} == {NEW_NAMES.get(i, i): (caps[i], fills[i]) for i in caps}


def test_a_level_of_a_skill_takes_mains_work() -> None:
    curve = [n for d in main() for n in d["curve_items"]]
    paces = {c["skill"]: c["xp_per_hour"] for c in old("cards") if "xp_per_hour" in c}
    tops = [r for r in rows("rates") if r["acts"]["on"] == "top"]
    assert len(tops) == len(curve) * len(paces)
    for skill, pace in paces.items():
        hours = [Fraction(r["sized_hh"]) for r in tops if r["acts"]["of"] == skill]
        assert [sum(hours[:n + 1]) * pace for n in range(len(hours))] == curve, skill


def test_a_level_makes_work_faster_where_mains_does() -> None:
    skills = {c["id"]: c["skill"] for c in old("cards") if "skill" in c}
    quick = {(skills[m["id"]], t["when"]["value"]) for t in old("triggers") for m in t["outcome"].get("modifiers", ()) if m["target"] == "work"}
    tops = [r for r in rows("rates") if r["acts"]["on"] == "top"]
    levels = {(r["acts"]["of"], int(r["id"].rpartition("_")[2])): not r.get("same_pace", False) for r in tops}
    assert quick and {level for level, faster in levels.items() if faster} == quick


def said(where: str) -> list[str]:
    here = sorted((r for r in rows("lines") if r["in"] == where and r["id"] not in GOES), key=lambda r: r["seq"])
    return [r["from"].removeprefix("old:") for r in here]


STRUCK = {"weave_wattle"}
"""Cards whose line of main's the page no longer says."""


def upsides() -> dict[str, str]:
    """Those with a figure in them, which the page's own words hold."""
    return {r["id"]: r["from"].partition("#")[2] for r in rows("ui-words") if r["kind"] == "upside"}


def test_an_upside_with_a_figure_is_the_cards_own() -> None:
    (weave,) = main()[2]["town_cards"]
    of = {c["id"]: c["upside_key"] for c in old("cards") if "upside_key" in c} | {weave["id"].format(lane="n1"): weave["upside_key"]}
    assert len(upsides()) == 8
    assert upsides() == {i: of[i] for i in upsides()}


def test_a_card_says_its_lines_in_order() -> None:
    for card in old("cards"):
        name = by_source("play", "source", "cards")[card["id"]]["id"]
        stages = [[key] for key in card.get("line_keys", ())]
        if stages:
            stages[-1] += card.get("finished", {}).get("line_keys", [])
        assert [said(f"{name}@{n}") for n in range(1, len(stages) + 1)] == [[key for key in stage if key not in CUT] for stage in stages], card["id"]
        label = [card[k] for k in ("label_key", "stage_key", "upside_key") if k in card and ("cards", card["id"], k) not in owed()
                 and not (k == "upside_key" and card["id"] in {*upsides(), *STRUCK})]
        assert said(f"card:{name}") == label, card["id"]


def test_each_cause_of_a_rate_has_mains_words() -> None:
    words = {r["id"]: r["text"] for r in rows("ui-words") if r["kind"] == "cause" and "when" not in r}
    standing = {r["id"]: r["label_key"] for r in old("standing")}
    strings = {k: v for d in main() for k, v in d.get("text", {}).items()}
    for row in rows("rates"):
        name = row["source"].rpartition("standing ")[2]
        if name in standing and row["acts"]["on"] in ("store", "need") and row["acts"]["of"] != "camp":
            key = row.get("shown_as", {}).get("word", "")
            assert words.get(key) == strings[standing[name]], row["id"]
    later = [(r["id"], r["text"], r["when"]) for r in rows("ui-words") if r["kind"] == "cause" and "when" in r]
    [named] = [r["when"] for r in rows("screen") if r["id"] == "n1_named"]
    assert later == [("action_n1_eating", strings["action_n1_eating_named"], named)]


def test_a_trigger_gives_and_says_what_it_did() -> None:
    sheet = by_source("beats", "serves", "triggers")
    chips = {c["when"]["id"]: c["on_line_key"] for c in main()[0]["chips"] if "on_line_key" in c}
    spoken = [t for t in old("triggers") if t["id"] in sheet]
    assert list(sheet) == [t["id"] for t in spoken]
    assert {t["id"] for t in old("triggers")} - set(sheet) == {"t_night", "t_screen_open"}
    for trigger in spoken:
        outcome, name = trigger["outcome"], trigger["id"]
        assert {g["what"]: g["amount"] for g in sheet[name].get("gives", ())} == items(outcome.get("stores", [])), name
        felt = [chips[trigger["when"]["id"]]] if trigger["when"]["id"] in chips else []
        ends = {u["id"] for u in outcome.get("unlocks", ())} >= {main()[0]["end_feature"]}
        told = [*outcome.get("line_keys", ()), *felt, *(main()[0]["end_line_keys"] if ends else ())]
        assert said(name) == told, name
        paid = [r["value"] for r in rows("owed") if (r["kind"], r["id"], r["field"]) == ("triggers", name, "modifiers")]
        kept = [m for m in outcome.get("modifiers", []) if (m["target"], m["id"]) != ("rate", "smoke_catch")]
        assert paid == [m for m in kept if m["target"] != "work"], name


def test_what_a_load_of_the_smoke_rack_pays() -> None:
    """Main adds the parts of its rate up before it takes them of the whole, so each is a sum of its own beside the first."""
    sheet = by_source("play", "source", "cards")
    raised = [(f"camp_level_{n}", m) for n, v in enumerate(camp_levels(), 1) for m in v["modifiers"]]
    raised += [(f"seen:{t['id']}", m) for t in old("triggers") for m in t["outcome"].get("modifiers", ())]
    counted = 0
    for card in (c for c in old("cards") if c.get("lane") == "smoke"):
        base = items(card["outcome"]["stores"])["smoked"]
        asked = [(w, m) for w, m in raised if (m["target"], m["id"]) == ("rate", card["id"])]
        more = [(w, base * Fraction(m["amount_bp"], 10000)) for w, m in asked if m["kind"] == "add_bp"]
        less = [(w, Fraction(m["amount_bp"], 10000)) for w, m in asked if m["kind"] == "mul_bp"]
        assert less == ([("seen:t_rack_lean", Fraction(5, 8))] if card["id"] == "smoke_catch" else [])
        paid = [(p["when"], Fraction(p["amount"])) for p in sheet[card["id"]]["pays"]]
        if less:
            ((then, by),) = less
            parts = [("", Fraction(base)), *((f"{w} & ", n) for w, n in more)]
            assert paid == [(f"{w}{no}{then}", n * k) for w, n in parts for no, k in (("!", 1), ("", by))]
        else:
            assert paid == [("always", base), *more], card["id"]
        counted += len(more)
    assert counted == 4


def test_a_first_finish_is_one_the_engine_can_see() -> None:
    """A card with no last stage is never done, and one worked by shares counts no bars: a store that nothing filled before says it."""
    sheet, beats = by_source("play", "source", "cards"), by_source("beats", "serves", "triggers")
    levels, cards = {r["state"]: r for r in rows("thresholds")}, {c["id"]: c for c in old("cards")}
    seen: dict[str, str] = {}
    for trigger in old("triggers"):
        asked = trigger["when"]
        if trigger["id"] not in beats or asked["subject_kind"] != "card_count":
            continue
        row, when = sheet[asked["id"]], beats[trigger["id"]]["when"]
        if trigger["id"] == "t_stack":
            assert when in levels, when
            worked = Fraction(cards["woodcutting"]["work_s"] * asked["value"], 3_600)
            assert (levels[when]["measures"], levels[when]["of"], Fraction(levels[when]["level"])) == ("practice", "woodcutting", worked)
        elif row["stages"] and asked["value"] < row["stages"]:
            assert when == f"stage:{row['id']}>={asked['value']}", trigger["id"]
        elif row["stages"]:
            assert when.split(" & ")[0] == f"done:{row['id']}", trigger["id"]
        elif when in levels:
            (made,) = cards[asked["id"]]["outcome"]["stores"]
            assert (levels[when]["of"], levels[when]["set"], levels[when]["level"]) == (made["store"], "at_least", made["items"])
            seen[trigger["id"]] = made["store"]
        else:
            assert when == f"stage:{row['id']}>=1", trigger["id"]
            assert row.get("passes") or ("triggers", trigger["id"], "when") in owed(), trigger["id"]
    assert seen == {"t_first_wood": "damp_wood", "t_nail": "stones", "t_first_roots": "roots"}
    endless = {r["id"] for r in rows("play") if r["stages"] is None}
    text = "".join((OPENING / f"{kind}.jsonl").read_text(encoding="utf-8") for kind in ("beats", "play", "lines", "rates", "screen", "states"))
    assert not [i for i in endless if re.search(rf"\bdone:{i}\b", text)]


def test_a_trigger_of_the_night_comes_when_mains_does() -> None:
    """Each by its own level, or by the clock's own step."""
    sheet, levels = by_source("beats", "serves", "triggers"), {r["state"]: r for r in rows("thresholds")}
    late = [t for d in main()[1:] for t in d["triggers"] if t["id"] in sheet and (
        t["when"]["subject_kind"] == "skill_level" or t["when"]["id"] in clock_stores())]
    assert len(late) > 80
    for trigger in late:
        asked, when = trigger["when"], sheet[trigger["id"]]["when"]
        assert asked["test"] == "at_least"
        if asked["subject_kind"] == "store":
            assert when == f"stage:{NEW_NAMES.get(asked['id'], asked['id'])}>={asked['value']}", trigger["id"]
        else:
            row = levels[when]
            assert (row["measures"], row["of"], row["set"], row["level"]) == ("skill", asked["id"], "at_least", asked["value"])


def test_a_trigger_of_a_store_comes_at_mains_amount() -> None:
    sheet, levels = by_source("beats", "serves", "triggers"), {r["state"]: r for r in rows("thresholds")}
    start = {s["id"]: s["initial_items"] for s in old("stores") if "initial_items" in s}
    asked = {t["id"]: t["when"] for d in main()[1:] for t in d["triggers"] if t["when"]["id"] in ("catch", "stock_ready", "h7_clock", "n1_worked")}
    assert len(asked) == 6
    for name, a in asked.items():
        when = sheet[name]["when"]
        if a["id"] == "h7_clock":
            assert (a["test"], a["value"], when) == ("at_most", 0, f"stage:h7_clock>={start['h7_clock']}"), name
        elif a["id"] == "stock_ready":
            assert when == f"stock_ready>={a['value']}", name
        else:
            assert (levels[when]["of"], levels[when]["set"], levels[when]["level"]) == (a["id"], a["test"], a["value"]), name


def test_a_card_opens_waits_and_shuts_with_mains_triggers() -> None:
    """A card that a trigger retires with nothing in its place is no longer offered once that trigger has come."""
    sheet, gone = by_source("play", "source", "cards"), 0
    told = {f"seen:{t['id']}": t["outcome"].get("unlocks", []) for d in main()[1:] for t in d["triggers"]}
    for card in old("cards"):
        if card["id"] not in ("sit_up", "look_out", "make_room", "raised_bed"):
            continue
        row = sheet[card["id"]]
        opens, _, shuts = row["when"].partition(" & !")
        assert set(opens.split(" | ")) == {w for w, us in told.items() for u in us if (u["unlock_kind"], u["id"]) == ("card", card["id"])}
        assert {shuts} - {""} == {w for w, us in told.items() for u in us if (u["unlock_kind"], u["id"]) == ("retired", card["id"])}
        gone += bool(shuts)
        waits = [f"stage:{r['id']}>={r['value']}" for r in card.get("requires", ())]
        assert [n["until"] for n in row.get("needs", ())] == waits
    assert gone == 1


def test_the_page_and_the_goal_change_with_mains_triggers() -> None:
    told: dict[str, str] = {}
    for t in old("triggers")[len(main()[0]["triggers"]):]:
        for u in t["outcome"].get("unlocks", ()):
            if u["unlock_kind"] == "feature":
                told[u["id"]] = " | ".join([*([told[u["id"]]] if u["id"] in told else []), f"seen:{t['id']}"])
    page, goals = {r["id"]: r["when"] for r in rows("screen")}, [r for r in rows("lines") if r["in"] == "goal"]
    assert [r["id"] for r in goals] == [a["text_key"] for a in reversed(old("aims"))]
    told |= {u["id"]: f"done:{c['id']}" for c in old("cards")[len(main()[0]["cards"]):] for u in c.get("finished", {}).get("unlocks", ()) if u["unlock_kind"] == "feature"}
    assert len(told) == 17 and {i: page[i] for i in told} == told
    after = {a["text_key"]: a["after"] for a in old("aims")[len(main()[0]["aims"]):]}
    named = [r for r in goals if r["id"] in after and after[r["id"]]["id"] in told]
    assert len(named) == 7 and all(r["when"] == told[after[r["id"]]["id"]] for r in named)


def test_levels_are_mains() -> None:
    levels = {r["state"]: r for r in rows("thresholds")}
    for chip in main()[0]["chips"]:
        row, when = levels[chip["id"]], chip["when"]
        assert (row["of"], row["set"], row["level"], row["ends"]) == (when["id"], when["test"], when["value"], when["release"])
    assert all(level.get("lifted_by") for level in camp_levels() if level.get("held"))
    for n, level in enumerate(camp_levels(), 1):
        assert levels[f"camp_level_{n}"]["level"] == level["at_items"]
        assert said(f"camp_{n}") == [key for key in level["line_keys"] if key not in CUT]
    asked = [t for r in (*old("cards"), *old("triggers")) for t in (r.get("when"), *r.get("requires", ()))
             if t and t["subject_kind"] in ("skill_level", "running")]
    assert asked
    for t in asked:
        assert any((r["of"], r["set"], r["level"]) == (t["id"], t["test"], t["value"]) for r in levels.values()), t


def test_stores_and_what_burns() -> None:
    caps = {r["acts"]["of"]: r["amount"] for r in rows("rates") if r["acts"]["on"] == "cap" and r["acts"]["op"] == "set"}
    held = {s["id"]: s["cap_items"] for s in old("stores")}
    assert len(caps) == 16
    assert caps == {i: held[i] for i in caps} | {"camp": camp_cap()}
    more = {(r["when"], r["acts"]["of"], r["amount"] * 10000) for r in rows("rates") if r["acts"]["on"] == "cap" and r["acts"]["op"] == "times"}
    raised = [(f"camp_level_{n}", m) for n, v in enumerate(camp_levels(), 1) for m in v["modifiers"]]
    raised += [(f"done:{c['id']}", m) for c in old("cards") for m in c.get("finished", {}).get("modifiers", ())]
    assert more == {(w, m["id"], m["amount_bp"]) for w, m in raised if m["target"] == "cap"}
    lifts = [(r["when"], r["amount"]) for r in rows("rates") if r["acts"]["on"] == "cap" and r["acts"]["op"] == "add"]
    marks = sorted(n["at_items"] for d in main() for n in d.get("camp_levels", ()))
    six, seven, eight = [m for m in marks if m > camp_cap()]
    assert lifts == [("done:take_stock", 1), ("camp_level_6", seven - six), ("camp_level_7", eight - 1 - seven), ("done:walk_ridge | done:n1_walk_ridge", 1)]
    assert next(n for n in camp_levels() if n["at_items"] == eight)["lifted_by"] == ["walk_ridge", "n1_walk_ridge"]
    burnt = {(r["acts"]["of"], r["amount"]) for r in rows("rates") if r["acts"]["on"] == "need" and r["acts"]["op"] == "add"}
    assert burnt == {(c["store"], c["items_per_hour"]) for r in old("standing") for c in r.get("costs", ()) if c["store"] in caps}


def test_her_cards_are_hers_alone_from_the_day_she_stays() -> None:
    """The one lane with a person of its own: a crew of one, who is in town from the card that main's lane opens with."""
    play = {r["id"]: r for r in rows("play")}
    hers = {i for i, r in play.items() if r.get("crew") == {"kind": "crew", "of": "n1"}}
    (weave,) = main()[2]["town_cards"]
    name = weave["id"].format(lane="n1")
    assert hers == {c["id"] for c in old("cards") if c.get("lane") == "n1"} | {name}
    assert "n1" in weave["lanes"] and play[name]["when"] == "seen:t_n1_weaves"
    assert Fraction(play[name]["work_hh"]) * 3600 == weave["work_s"]
    assert play[name]["brings"] == items(weave["outcome"]["stores"])
    assert {t["what"]: t["amount"] for t in play[name]["takes"]} == items(weave["inputs"])
    opens = next(f"done:{c['id']}" for c in old("cards") for u in c.get("finished", {}).get("unlocks", ()) if u == {"unlock_kind": "feature", "id": "n1"})
    (crew,), (person,) = rows("crews"), [r for r in rows("people") if r["person"] != "player"]
    assert (crew["crew"], crew["size"], crew["members"]) == ("n1", 1, [person["person"]])
    assert crew["when"] == person["when"] == opens
    gone = {u["id"]: (f"seen:{t['id']}", u["replaced_by"]) for t in old("triggers") for u in t["outcome"].get("unlocks", ()) if "replaced_by" in u}
    assert {i: (play[i]["retired_by"], play[i]["share_to"]) for i in gone} == gone and "n1_gather" in gone


@pytest.mark.parametrize("kind", CARRIED)
def test_no_field_is_left_out_unsaid(kind: str) -> None:
    assert old(kind) if kind != "skills" else main()[0][kind]
    missing = [(kind, r["id"], field) for r in old(kind) for field in r
               if field not in CARRIED[kind] | UNREAD.get(kind, set()) and (kind, r["id"], field) not in owed() | NEEDS]
    assert not missing


def test_it_ends_on_mains_last_record() -> None:
    assert main()[2]["end_feature"] == json.loads((OPENING / "stretch.json").read_text(encoding="utf-8"))["ends"]
