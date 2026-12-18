"""What is wrong with the sheets: names that don't exist, answers nobody reacts to, lines that can't play."""
from __future__ import annotations

import random
import re
from collections import Counter, defaultdict
from collections.abc import Iterator

import sheet_conditions as conditions
from sheet_model import Record, Run, Sheet, change_of
from sheet_play import Table
from sheet_words import holds

SLOTS = ("chatter", "return", "goal", "nag", "journal", "screen")
CONDITIONAL = ("beats", "offers", "play", "lines", "people", "scene", "screen", "rates")
NOBODY = ("telling", "journal")
RUNS = 400
VISITS = 30
"""Visits a random player has for each sheet."""


class Names:
    """Every id declared so far, by what a condition may call it."""

    def __init__(self) -> None:
        self.by: dict[str, set[str]] = defaultdict(set)
        self.by["state"] = {"away"}
        self.values: dict[str, list[str]] = {"away": []}
        self.plays: set[str] = set(SLOTS)

    def add(self, sheet: Sheet) -> None:
        beats, offers, cards = ({r["id"] for r in sheet[k]} for k in ("beats", "offers", "play"))
        for kind, ids in (("seen", beats), ("open", offers), ("stage", cards), ("done", cards), ("sent", cards), ("party", cards),
                          ("days", beats | offers | cards), ("visited", beats | offers | cards | {"start"})):
            self.by[kind] |= ids
        self.plays |= beats | {f"built:{c}" for c in cards}
        self.plays |= {f"{o['id']}={a['id']}" for o in sheet["offers"] for a in [*o["answers"], {"id": "left"}]}
        self.plays |= {f"{o['id']}>{a['id']}" for o in sheet["offers"] for a in change_of(o)["answers"]}
        self.plays |= {f"{c['id']}={x['id']}" for c in sheet["play"] for x in c.get("outcomes", [])}
        for s in sheet["states"]:
            self.by["state"].add(s["id"])
            self.values[s["id"]] = s.get("values", [])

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
            if k not in self.by["state"] or (self.values[k] and v not in self.values[k]):
                yield f"sets {k}={v}, which isn't declared"

    def place(self, where: str) -> bool:
        """Whether a line's `in` is somewhere a line can play."""
        card, at, _ = where.partition("@")
        return card in self.by["stage"] if at else where in self.plays or where.startswith("card:")


def problems(sheets: list[Sheet]) -> list[str]:
    names, out, ids = Names(), list[str](), Counter[str]()
    for sheet in sheets:
        names.add(sheet)
        out += [f"{sheet.id}: {x}" for x in _sheet(sheet, names)]
        ids.update(r["id"] for k in ("states", "beats", "play", "lines") for r in sheet[k])
    return out + [f"{i} is declared {n} times" for i, n in ids.items() if n > 1]


def _sheet(sheet: Sheet, names: Names) -> Iterator[str]:
    for key in ("opens", "ends"):
        yield from names.wrong(sheet.head[key])
    for kind in CONDITIONAL:
        for r in sheet[kind]:
            who = r.get("id") or r.get("person")
            for key in ("when", "until"):
                yield from (f"{kind} {who}: {w}" for w in names.wrong(r.get(key, "always")))
    for state in sheet["states"]:
        for rule in state.get("rule", []):
            yield from (f"state {state['id']}: {w}" for w in names.wrong(rule["when"]))
    yield from _lines(sheet, names)
    yield from _offers(sheet, names)
    yield from _beats(sheet, names)
    yield from _play(sheet, names)


def _lines(sheet: Sheet, names: Names) -> Iterator[str]:
    slots: dict[tuple[str, int], list[Record]] = defaultdict(list)
    casts = {b["id"]: b["who"] for b in sheet["beats"]}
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
    ids = {line["id"] for line in sheet["lines"]}
    for offer in sheet["offers"]:
        change = change_of(offer)
        for when in (change["until"], offer.get("again", "always")):
            yield from (f"offer {offer['id']}: {w}" for w in names.wrong(when))
        groups: list[tuple[str, list[Record]]] = [("=", offer["answers"]), (">", change["answers"])]
        if offer["left"]:
            groups.append(("=", [{"id": "left", "card": [], **offer["left"]}]))
        elif offer.get("holds") not in ids:
            yield f"offer {offer['id']}: never left, and no line says what waits for it"
        for mark, answers in groups:
            for a in answers:
                if f"{offer['id']}{mark}{a['id']}" not in said:
                    yield f"offer {offer['id']}: nobody reacts to {a['id']}{' as a change' if mark == '>' else ''}"
                wrong = [*names.unset(a["sets"]), *names.wrong(a.get("when", "always"))]
                yield from (f"offer {offer['id']}: {w}" for w in wrong)
                yield from (f"offer {offer['id']}: no line {i}" for i in [*a["card"], a.get("grey")] if i and i not in ids)
        if offer["told"] not in ids:
            yield f"offer {offer['id']}: no line {offer['told']}"


def _beats(sheet: Sheet, names: Names) -> Iterator[str]:
    said = {line["in"] for line in sheet["lines"]}
    for beat in sheet["beats"]:
        kind, _, card = beat["lands"].partition(":")
        if kind not in ("visit", "light", "card") or (kind == "card" and card.partition("@")[0] not in names.by["stage"]):
            yield f"beat {beat['id']} lands on nothing: {beat['lands']!r}"
        if beat["id"] not in said:
            yield f"beat {beat['id']} has no words"
        yield from (f"beat {beat['id']}: {w}" for w in names.unset(beat["sets"]))
        for undone in beat.get("reopens", []):
            yield from (f"beat {beat['id']}: {w}" for w in names.wrong(undone["when"]))
            if undone["card"] not in names.by["stage"]:
                yield f"beat {beat['id']} reopens no card: {undone['card']}"
        for case in [*beat.get("takes", []), *beat.get("gives", [])]:
            yield from (f"beat {beat['id']}: {w}" for w in names.wrong(case["when"]))


def _play(sheet: Sheet, names: Names) -> Iterator[str]:
    said = {line["in"] for line in sheet["lines"]}
    ids = {line["id"] for line in sheet["lines"]}
    for card in sheet["play"]:
        if f"card:{card['id']}" not in said:
            yield f"card {card['id']} has no label"
        yield from (f"card {card['id']}: {w}" for w in names.wrong(card.get("odds_known", "always")))
        for o in card.get("outcomes", []):
            yield from (f"card {card['id']}: {o['id']}: {w}" for w in _odds(o["odds"], names))
            if f"{card['id']}={o['id']}" not in said:
                yield f"card {card['id']}: nobody tells {o['id']}"
            yield from (f"card {card['id']}: {w}" for w in names.unset(o["sets"]))
    for s in sheet["screen"]:
        yield from (f"screen {s['id']}: no line {i}" for i in s.get("lines", []) if i not in ids)


def _odds(odds: float | list[Record] | None, names: Names) -> Iterator[str]:
    """`odds` is a number, or a list of {"when", "odds"} whose last always holds."""
    listed: list[Record] = odds if isinstance(odds, list) else [{"when": "always", "odds": odds}]
    for entry in listed:
        yield from names.wrong(entry["when"])
        if not isinstance(entry["odds"], (int, float)) or entry["odds"] <= 0:
            yield "no odds to roll"
    if not listed or listed[-1]["when"] != "always":
        yield "no odds that always fit"


def walk(sheets: list[Sheet], seed: int) -> Run:
    """One random player to the end of the last sheet, who may answer late or never, change answers, send anybody who can
    go, put one card off, leave another after its first stage, and go away."""
    rng, run = random.Random(seed), Run()
    order = [c["id"] for s in sheets for c in s["play"]]
    # Every other player leaves one card after its first stage. They take the cards in turn, so none is missed as the list grows.
    dropped = order[seed // 2 % len(order)] if seed % 2 else None
    rng.shuffle(order)
    lazy = rng.random()
    shunned = rng.choice(order) if rng.random() < 0.3 else None
    visits = VISITS * len(sheets)
    for n in range(visits):
        table = Table(sheets, run)
        _answer(table, rng, lazy)
        away = rng.choice((3, 5, 14, 60)) if rng.random() < 0.08 else 0
        _send(table, rng)
        table.visit([c for c in order if rng.random() > lazy / 2 and (c != shunned or n > visits / 2)
                     and not (c == dropped and run.stages.get(c))], away)
        _odd(table, rng)
        if holds(sheets[-1].head["ends"], run) and rng.random() < 0.3:
            break
    return run


def _answer(table: Table, rng: random.Random, lazy: float) -> None:
    for offer in list(table.every("offers")):
        change, open_now = change_of(offer), offer["id"] in table.run.asked
        if not open_now and not (table.run.value("state", offer["id"]) and holds(change["until"], table.run)):
            continue
        answers: list[Record] = offer["answers"] if open_now else change["answers"]
        able: list[str] = [a["id"] for a in answers if holds(a.get("when", "always"), table.run)]
        if able and rng.random() > (lazy if open_now else 0.8):
            table.answer(offer["id"], rng.choice(able))


def _send(table: Table, rng: random.Random) -> None:
    """Somebody who can go is picked for each open job."""
    for card in table.cards():
        if not isinstance(card["who"], str) and card["id"] not in table.run.sent:
            party: Record = card["who"]
            table.send(card["id"], rng.sample(party["from"], rng.randint(party.get("least", 1), party["slots"])))


def _odd(table: Table, rng: random.Random) -> None:
    """States the reader's plain numbers never reach (a bare pot) come up now and then."""
    for state in table.every("states"):
        if state.get("odd"):
            table.run.states[state["id"]] = rng.random() < 0.1


def coverage(sheets: list[Sheet], runs: int = RUNS) -> list[str]:
    """Lines many random players never met, and answers nothing in their own stretch reads after the first reply."""
    said, ended = set[str](), 0
    for seed in range(runs):
        run = walk(sheets, seed)
        said |= set(run.said)
        ended += holds(sheets[-1].head["ends"], run)
    out = [f"{ended} of {runs} random players reached the end"]
    for sheet in sheets:
        spoken = [x for x in sheet["lines"] if not x["in"].startswith(("card:", "built:", "goal"))]
        out += [f"{sheet.id}: nobody ever met line {x['id']} ({x['when']})" for x in spoken if x["id"] not in said]
        read = {(a.name, a.val) for k in ("lines", "scene", "people") for x in sheet[k] for a in conditions.atoms(conditions.parse(x["when"]))}
        for offer in sheet["offers"]:
            unread = [a for a in [*(a["id"] for a in offer["answers"]), *(["left"] if offer["left"] else [])] if (offer["id"], a) not in read]
            out += [f"{sheet.id}: after the reply, nothing here names {offer['id']}={a}" for a in unread]
    return out
