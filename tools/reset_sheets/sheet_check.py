"""What is wrong with the sheets: names that don't exist, answers nobody reacts to, lines that can't play."""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Iterator
from pathlib import Path

import sheet_cards as cards
import sheet_conditions as conditions
import sheet_crews as crews
from sheet_model import OPENING, ROOT, Record, Sheet, change_of, greys_of, settings_of, value_cases
from sums import check as sums

LONG_WORK = ("dead", "paper", "road", "record", "north")
"""The rows of the town's long work, in the order the Book has them."""
SLOTS = ("chatter", "return", "goal", "nag", "journal", "screen", "raid", *(f"long_work:{row}" for row in LONG_WORK))
CONDITIONAL = ("beats", "offers", "play", "lines", "people", "scene", "screen", "rates")
NOBODY = ("telling", "journal")


class Names:
    """Every id declared so far, by what a condition may call it."""

    def __init__(self) -> None:
        self.by: dict[str, set[str]] = defaultdict(set)
        self.by["state"] = {"away", "just_back"}
        self.values: dict[str, list[str]] = {"away": [], "just_back": []}
        self.plays: set[str] = set(SLOTS)
        self.stretches: list[str] = []
        self.people: set[str] = set()
        self.crews: set[str] = set()

    def add(self, sheet: Sheet) -> None:
        beats, offers, cards = ({r["id"] for r in sheet[k]} for k in ("beats", "offers", "play"))
        waiting = {b["id"] for b in sheet["beats"] if not b["lands"].startswith("card:")}
        for kind, ids in (("seen", beats), ("waits", waiting), ("open", offers), ("stage", cards), ("begun", cards), ("done", cards), ("sent", cards), ("party", cards),
                          ("days", beats | offers | cards), ("visited", beats | offers | cards | {"start"}), ("sign", beats)):
            self.by[kind] |= ids
        self.plays |= beats | {f"built:{c}" for c in cards} | {f"row:{o}" for o in offers}
        self.plays |= {f"{o['id']}={a['id']}" for o in sheet["offers"] for a in [*o["answers"], {"id": "left"}]}
        self.plays |= {f"{o['id']}>{a['id']}" for o in sheet["offers"] for a in change_of(o)["answers"]}
        self.plays |= {f"{c['id']}={x['id']}" for c in sheet["play"] for x in c.get("outcomes", [])}
        for s in sheet["states"]:
            self.by["state"].add(s["id"])
            self.values[s["id"]] = s.get("values", [])
        self.people |= {p["person"] for p in sheet["people"]}
        self.plays |= {f"person:{p}" for p in self.people}
        self.crews |= {c["crew"] for c in sheet["crews"]}
        self.plays |= {v for b in sheet["beats"] for v in self.values.get(b.get("says", ""), [])}

    def wrong(self, text: str) -> Iterator[str]:
        try:
            node = conditions.parse(text)
        except conditions.BadCondition as e:
            yield str(e)
            return
        for a in conditions.atoms(node):
            if a.name not in self.by[a.kind]:
                yield f"no {a.kind} called {a.name!r} in {text!r}"
            elif a.kind == "state" and a.op in ("=", "!=") and self.values[a.name] and a.val not in self.values[a.name]:
                yield f"{a.name} is never {a.val!r} in {text!r}"

    def unset(self, sets: Record) -> Iterator[str]:
        for k, v in sets.items():
            if k not in self.by["state"] or (v is not None and self.values[k] and v not in self.values[k]):
                yield f"sets {k}={v}, which isn't declared"

    def place(self, where: str) -> bool:
        """Whether a line's `in` is somewhere a line can play."""
        card, at, _ = where.partition("@")
        return card in self.by["stage"] if at else where in self.plays or where.startswith("card:")


def renamed(sheets: list[Sheet]) -> dict[str, str]:
    """The cards that a later stretch has again under an opening card's id, and the name the game gives the later one, by the
    opening's `share` row (app/ashfall_app/design/compile/carried.py)."""
    return {r["id"]: r["to"] for s in sheets for r in s["carried"]
            if r["keeps"] == "share" and any(c["id"] == r["id"] for later in sheets if later.id != s.id for c in later["play"])}


def problems(sheets: list[Sheet], root: Path = ROOT) -> list[str]:
    names, out, ids = Names(), list[str](), Counter[str]()
    for sheet in sheets:
        names.add(sheet)
        names.stretches.append(sheet.id)
        out += [f"{sheet.id}: {x}" for x in _sheet(sheet, names)]
        ids.update(r["id"] for k in ("states", "beats", "play", "lines") for r in sheet[k])
    twins = renamed(sheets)
    out += [f"{i} is declared {n} times" for i, n in ids.items() if n > (2 if i in twins else 1)]
    return out + sums.problems(sheets, names, root)


def sum_problems(sheets: list[Sheet], root: Path = ROOT) -> list[str]:
    """Only what is wrong with the blanks' sums."""
    names = Names()
    for sheet in sheets:
        names.add(sheet)
    return sums.problems(sheets, names, root)


def _sheet(sheet: Sheet, names: Names) -> Iterator[str]:
    for key in ("opens", "ends"):
        yield from names.wrong(sheet.head[key])
    for entry in sheet.head.get("closes", []):
        yield from (f"closes: {w}" for w in names.wrong(entry["when"]))
        yield from (f"closes no {k[:-1]} called {i}" for k, by in (("offers", "open"), ("cards", "stage")) for i in entry.get(k, []) if i not in names.by[by])
        yield from (f"closes the talk of {i}, which isn't an earlier stretch" for i in entry.get("talk", []) if i not in names.stretches[:-1])
    for kind in CONDITIONAL:
        for r in sheet[kind]:
            who = r.get("id") or r.get("person")
            for key in ("when", "until"):
                yield from (f"{kind} {who}: {w}" for w in names.wrong(r.get(key, "always")))
    for state in sheet["states"]:
        for rule in state.get("rule", []):
            yield from (f"state {state['id']}: {w}" for w in names.wrong(rule["when"]))
        if "fixed" in state:
            yield from (f"state {state['id']}: {w}" for w in names.wrong(state["fixed"]))
            if "rule" not in state:
                yield f"state {state['id']} is fixed and has no rule"
    yield from _lines(sheet, names)
    yield from _offers(sheet, names)
    yield from _beats(sheet, names)
    yield from _play(sheet, names)
    yield from crews.problems(sheet, names)


def _lines(sheet: Sheet, names: Names) -> Iterator[str]:
    slots: dict[tuple[str, int], list[Record]] = defaultdict(list)
    casts = {b["id"]: b["who"] for b in sheet["beats"]}
    for beat in sheet["beats"]:
        for value in names.values.get(beat.get("says", ""), []):
            casts[value] = [p for p in casts.get(value, beat["who"]) if p in beat["who"]]
    for line in sheet["lines"]:
        if not names.place(line["in"]):
            yield f"line {line['id']} plays nowhere: {line['in']!r}"
        if line["who"] not in [*NOBODY, *casts.get(line["in"], [line["who"]])]:
            yield f"line {line['id']}: {line['who']} isn't in that scene"
        blanks = set(re.findall(r"\{(\w+)\}", line["text"]))
        if blanks != set(line.get("fills", {})):
            yield f"line {line['id']}: blanks {sorted(blanks)} don't match its fills"
        slots[line["in"], line["seq"]].append(line)
    for (where, seq), versions in slots.items():
        early = [v["id"] for v in versions[:-1] if v["when"] == "always"]
        if early:
            yield f"{where} {seq}: {early} hides the versions after it"
        if versions[-1]["when"] != "always" and not versions[-1].get("silent"):
            yield f"{where} {seq}: no version that always fits, and it isn't marked silent"


def _offers(sheet: Sheet, names: Names) -> Iterator[str]:
    said = {line["in"] for line in sheet["lines"]}
    ids = {line["id"]: line["in"] for line in sheet["lines"]}
    for offer in sheet["offers"]:
        if offer.get("pick", True) is not True:
            yield f"offer {offer['id']}: pick can only be true"
        for key in ("told", "holds"):
            if ids.get(offer.get(key), f"card:{offer['id']}") != f"card:{offer['id']}":
                yield f"offer {offer['id']}: its {key} line is in {ids[offer[key]]!r}, where nobody sees it"
        change = change_of(offer)
        for when in (change["until"], offer.get("again", "always")):
            yield from (f"offer {offer['id']}: {w}" for w in names.wrong(when))
        groups: list[tuple[str, list[Record]]] = [("=", offer["answers"]), (">", change["answers"])]
        if offer["left"]:
            groups.append(("=", [{"id": "left", "card": [], **offer["left"]}]))
        elif offer.get("holds") not in ids and ("holds" in offer or sheet.id != OPENING):
            yield f"offer {offer['id']}: never left, and no line says what waits for it"
        for mark, answers in groups:
            for a in answers:
                if a.get("counts", "no") != "no":
                    yield f"offer {offer['id']}: {a['id']} can't count as {a['counts']}"
                if f"{offer['id']}{mark}{a['id']}" not in said:
                    yield f"offer {offer['id']}: nobody reacts to {a['id']}{' as a change' if mark == '>' else ''}"
                wrong = [*names.unset(a["sets"]), *names.wrong(a.get("when", "always"))]
                yield from (f"offer {offer['id']}: {w}" for w in wrong)
                yield from (f"offer {offer['id']}: no line {i}" for i in [*a["card"], *greys_of(a, "line")] if i not in ids)
                yield from (f"offer {offer['id']}: {a['id']}: {w}" for when in greys_of(a, "when") for w in names.wrong(when))
                yield from (f"offer {offer['id']}: {a['id']}: {w}" for w in _cases(a.get("cost", {}), "cost", names))
        told_due = offer["told"] is not None if "told" in offer else sheet.id != OPENING
        if told_due and offer.get("told") not in ids:
            yield f"offer {offer['id']}: no line {offer.get('told')}"
        if f"row:{offer['id']}" not in said and not _asks(sheet, offer):
            yield f"offer {offer['id']}: no line asks it in a closed row"


def _asks(sheet: Sheet, offer: Record) -> bool:
    """Whether its card has a line of its own that always holds, besides those that the record names."""
    answers = [*offer["answers"], *change_of(offer)["answers"]]
    named = {offer.get("told"), offer.get("holds"), *(i for a in answers for i in [*a["card"], *greys_of(a, "line")])}
    own = [line for line in sheet["lines"] if line["in"] == f"card:{offer['id']}"]
    taken = {line["seq"] for line in own if line["id"] in named}
    return any(line["seq"] not in taken and line["when"] == "always" and line["text"] for line in own)


def _beats(sheet: Sheet, names: Names) -> Iterator[str]:
    said = {line["in"] for line in sheet["lines"]}
    for beat in sheet["beats"]:
        kind, _, card = beat["lands"].partition(":")
        if kind not in ("visit", "light", "card", *(("now",) if sheet.id == OPENING else ())) or (kind == "card" and card.partition("@")[0] not in names.by["stage"]):
            yield f"beat {beat['id']} lands on nothing: {beat['lands']!r}"
        if "says" not in beat:
            if beat["id"] not in said and beat["lands"] != "now":
                yield f"beat {beat['id']} has no words"
        elif not names.values.get(beat["says"]):
            yield f"beat {beat['id']} says {beat['says']!r}, which is no state with values"
        else:
            yield from (f"beat {beat['id']} has no words for {beat['says']}={v}" for v in names.values[beat["says"]] if v not in said)
            yield from (f"beat {beat['id']} says {v}, which is a beat's own id" for v in names.values[beat["says"]] if v in names.by["seen"])
        yield from (f"beat {beat['id']}: {w}" for w in names.unset(beat["sets"]))
        yield from (f"beat {beat['id']}: {w}" for w in names.wrong(beat.get("bill_from", "always")))
        yield from (f"beat {beat['id']} waits for {p}, who isn't in that scene" for p in beat.get("waits_for", []) if p not in beat["who"])
        for undone in beat.get("reopens", []):
            yield from (f"beat {beat['id']}: {w}" for w in names.wrong(undone["when"]))
            if undone["card"] not in names.by["stage"]:
                yield f"beat {beat['id']} reopens no card: {undone['card']}"
        for cleared in beat.get("clears", []):
            yield from (f"beat {beat['id']}: {w}" for w in names.wrong(cleared["when"]))
            yield from (f"beat {beat['id']} clears no state: {s}" for s in cleared["states"] if s not in names.by["state"])
            if cleared["scene"] not in names.by["seen"]:
                yield f"beat {beat['id']} clears no scene: {cleared['scene']}"
        for case in [*beat.get("takes", []), *beat.get("gives", [])]:
            yield from (f"beat {beat['id']}: {w}" for w in names.wrong(case["when"]))


def _play(sheet: Sheet, names: Names) -> Iterator[str]:
    said = {line["in"] for line in sheet["lines"]}
    ids = {line["id"] for line in sheet["lines"]}
    for card in sheet["play"]:
        if f"card:{card['id']}" not in said and not card.get("passes"):
            yield f"card {card['id']} has no label"
        yield from (f"card {card['id']}: {w}" for w in names.wrong(card.get("odds_known", "always")))
        if not isinstance(card.get("who", ""), str):
            yield from (f"card {card['id']}: {w}" for x in card["who"].get("leaves_out", []) for w in names.wrong(x["when"]))
            yield from (f"card {card['id']}: {w}" for w in names.wrong(card["who"].get("waits", "always")))
            yield from (f"card {card['id']}: {w}" for w in _cases(card["who"]["slots"], "slots", names))
        for s in settings_of(card):
            yield from (f"card {card['id']}: its setting {w}" for c in value_cases(s) for v in c["values"] for w in names.unset({s["state"]: v}))
            yield from (f"card {card['id']}: {w}" for w in _cases(value_cases(s), "values", names))
        yield from (f"card {card['id']}: {w}" for w in cards.problems(card, names.wrong, names.by["stage"], names.crews, sheet.id == OPENING))
        yield from (f"card {card['id']}: {w}" for k in ("inputs", "work_hh", "skill") for w in _cases(card[k], k, names))
        yield from (f"card {card['id']}: {w}" for w in _cases(card.get("hours_out", 0), "hours", names))
        yield from (f"card {card['id']}: {w}" for n in card.get("needs", []) for w in names.wrong(n["until"]))
        for mark in card.get("marks", []):
            yield from (f"card {card['id']}: {w}" for w in [*names.wrong(mark["when"]), *names.unset(mark["sets"])])
        if card.get("outcomes", [{}])[0].get("worst"):
            yield f"card {card['id']}: its first outcome is the best and can't be a worst one"
        if any(o.get("harms") for o in card.get("outcomes", [])) and any(o.get("worst") and not o.get("harms") for o in card["outcomes"]):
            yield f"card {card['id']}: somebody can be hurt, so an outcome that hurts nobody isn't a worst one"
        for o in card.get("outcomes", []):
            yield from (f"card {card['id']}: {o['id']}: {w}" for w in [*names.wrong(o.get("when", "always")), *_odds(o["odds"], names)])
            if f"{card['id']}={o['id']}" not in said:
                yield f"card {card['id']}: nobody tells {o['id']}"
            yield from (f"card {card['id']}: {w}" for w in names.unset(o["sets"]))
    for s in sheet["screen"]:
        yield from (f"screen {s['id']}: no line {i}" for i in s.get("lines", []) if i not in ids)


def _cases(price: str | int | Record | list[Record], what: str, names: Names) -> Iterator[str]:
    """A price or a number of places is one thing, or a list of {"when", what} whose last always holds."""
    listed: list[Record] = price if isinstance(price, list) else [{"when": "always"}]
    for case in listed:
        yield from names.wrong(case["when"])
    if not listed or listed[-1]["when"] != "always":
        yield f"no {what} that always {'fits' if what == 'cost' else 'fit'}"


def _odds(odds: float | list[Record] | None, names: Names) -> Iterator[str]:
    """`odds` is a number, or a list of {"when", "odds"} whose last always holds."""
    listed: list[Record] = odds if isinstance(odds, list) else [{"when": "always", "odds": odds}]
    for entry in listed:
        yield from names.wrong(entry["when"])
        if not isinstance(entry["odds"], (int, float)) or entry["odds"] <= 0:
            yield "no odds to roll"
    if not listed or listed[-1]["when"] != "always":
        yield "no odds that always fit"
