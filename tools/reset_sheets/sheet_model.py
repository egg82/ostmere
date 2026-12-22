"""Load the build sheets into plain records, in story order, and keep a run's state over them."""
from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import sheet_conditions as conditions

Record = dict[str, Any]
Value = str | int | bool | list[str] | None
FILES = ("states", "beats", "offers", "play", "lines", "people", "scene", "screen", "rates")
ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5}
TALK = ("chatter", "nag", "journal", "screen")
"""The slots of the daily talk that a later stretch can close."""
LAST = {"the-close": (5, 100), "after-the-ending": (6, 0)}
"""The folders not named for an act and a number."""


def story_order(folder: str) -> tuple[int, int, str]:
    act, _, number = folder.partition("-")
    return *LAST.get(folder, (ROMAN.get(act, 9), int(number) if number.isdigit() else 99)), folder


@dataclass
class Sheet:
    id: str
    head: Record
    records: dict[str, list[Record]]

    def __getitem__(self, kind: str) -> list[Record]:
        return self.records[kind]


def settings_of(card: Record) -> list[Record]:
    """What the player can set on a card: nothing, one thing or a list of them."""
    setting: Record | list[Record] = card.get("setting") or list[Record]()
    return [setting] if isinstance(setting, dict) else setting


def value_cases(setting: Record) -> list[Record]:
    """A setting's values as a list of cases: a plain list of them always holds."""
    values: list[Record | str | int] = setting["values"]
    cases = [v for v in values if isinstance(v, dict)]
    return cases or [{"when": "always", "values": values}]


def greys_of(answer: Record, key: str) -> list[str]:
    """`grey` is one line, or a list of {"when", "line"} where it can be that none holds and the answer isn't shown."""
    grey: str | list[Record] | None = answer.get("grey")
    listed: list[Record] = grey if isinstance(grey, list) else [{"when": "always", "line": grey}] if grey else []
    return [g[key] for g in listed]


def change_of(offer: Record) -> Record:
    """What an offer's answer can be changed to, and until when. No answers if it can't be."""
    none: Record = {"answers": [], "until": "always"}
    return offer.get("change") or none


def closed(sheets: list[Sheet]) -> list[Sheet]:
    """The sheets with every question, card and stretch's daily talk that a later one `closes` shut while that entry's `when` holds."""
    shut, quiet = defaultdict[str, list[str]](list), defaultdict[str, list[str]](list)
    for entry in (e for s in sheets for e in s.head.get("closes", [])):
        for name in [*entry.get("offers", []), *entry.get("cards", [])]:
            shut[name].append(f"!({entry['when']})")
        for stretch in entry.get("talk", []):
            quiet[stretch].append(f"!({entry['when']})")
    if not shut and not quiet:
        return sheets
    return [replace(s, records=s.records | {k: [_shut(r, shut.get(r["id"], [])) for r in s[k]] for k in ("offers", "play")}
                    | ({"lines": [_shut(r, quiet[s.id]) if r["in"] in TALK else r for r in s["lines"]]} if s.id in quiet else {})) for s in sheets]


def _shut(record: Record, bars: list[str]) -> Record:
    """An offer or a card that can't be asked, changed or worked on while it is barred."""
    def barred(when: str) -> str:
        return " & ".join([*([] if when == "always" else [f"({when})"]), *bars])
    if not bars:
        return record
    out = record | {k: barred(record[k]) for k in ("when", "again") if k in record}
    return out | {"change": record["change"] | {"until": barred(record["change"]["until"])}} if record.get("change") else out


def _jsonl(folder: Path, kind: str) -> list[Record]:
    """`kind.jsonl` and any `kind-*.jsonl` beside it: a long sheet splits its lines over several files."""
    out: list[Record] = []
    for path in sorted([*folder.glob(f"{kind}.jsonl"), *folder.glob(f"{kind}-*.jsonl")]):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip():
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError as e:
                    raise SystemExit(f"{path}:{n}: {e}") from e
    return out


def load(root: Path, upto: str | None = None) -> list[Sheet]:
    """Every sheet under `root` in story order, stopping after `upto`."""
    sheets: list[Sheet] = []
    for folder in sorted((p.parent for p in root.glob("*/stretch.json")), key=lambda p: story_order(p.name)):
        head = json.loads((folder / "stretch.json").read_text(encoding="utf-8"))
        sheets.append(Sheet(folder.name, head, {k: _jsonl(folder, k) for k in FILES}))
        if folder.name == upto:
            break
    if not sheets:
        raise SystemExit(f"no sheets under {root}")
    return sheets


@dataclass
class Run:
    """One player's game so far. Everything here goes in the save file."""

    states: dict[str, Value] = field(default_factory=dict[str, Value])
    rules: dict[str, list[Record]] = field(default_factory=dict[str, list[Record]])
    """States worked out from others: the first rule whose `when` holds gives the value."""
    fixed: dict[str, str] = field(default_factory=dict[str, str])
    """When each rule marked `fixed` is read for the last time."""
    kept: dict[str, Value] = field(default_factory=dict[str, Value])
    """What those rules gave then. They keep it from there on."""
    whens: dict[str, str] = field(default_factory=dict[str, str])
    """Each beat's `when`, for `waits:`."""
    seen: list[str] = field(default_factory=list[str])
    stages: dict[str, int] = field(default_factory=dict[str, int])
    full: dict[str, int] = field(default_factory=dict[str, int])
    sent: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    asked: dict[str, float] = field(default_factory=dict[str, float])
    """Each question on screen, and the day it was first shown."""
    again: list[str] = field(default_factory=list[str])
    """Questions asked a second time."""
    changeable: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    """What each answered question could be changed to when it was last shown in full."""
    said: list[str] = field(default_factory=list[str])
    effort: dict[str, float] = field(default_factory=dict[str, float])
    """Hand-hours put into each card's next stage."""
    owed: dict[str, int] = field(default_factory=dict[str, int])
    """Stones each card's next stage still waits for."""
    at: dict[str, tuple[float, int]] = field(default_factory=dict[str, tuple[float, int]])
    """When each beat, card and question first happened: the day, and the count of days visited."""
    day: float = -0.5
    visited: list[int] = field(default_factory=list[int])
    stones: int = 0
    """Stones carried home and not yet used."""

    def value(self, kind: str, name: str) -> Value:
        if kind == "state":
            if name in self.kept:
                return self.kept[name]
            if name in self.rules:
                return next((r["value"] for r in self.rules[name] if conditions.parse(r["when"]).holds(self)), None)
            return self.states.get(name)
        if kind == "waits":
            return name not in self.seen and conditions.parse(self.whens[name]).holds(self)
        if kind in ("days", "visited"):
            day, count = self.at.get(name, (None, 0))
            return None if day is None else int(self.day - day) if kind == "days" else len(self.visited) - count
        stage = self.stages.get(name, 0)
        return {"seen": name in self.seen, "stage": stage, "open": name in self.asked,
                "done": 0 < self.full.get(name, 0) <= stage, "sent": self.sent.get(name, []),
                "party": len(self.sent.get(name, []))}[kind]

    def mark(self, name: str) -> None:
        self.at.setdefault(name, (self.day, len(self.visited)))

    def put(self, sets: Record) -> None:
        """Store what a beat, an answer or an outcome sets. "+1" adds to a count."""
        for name, value in sets.items():
            adds = isinstance(value, str) and value[:1] in "+-" and value[1:].isdigit()
            self.states[name] = int(str(self.states.get(name) or 0)) + int(value) if adds else value
        self.settle()

    def settle(self) -> None:
        """Keep every rule whose `fixed` has come to hold, all of them as they stand at the same moment."""
        self.kept |= {n: self.value("state", n) for n, when in self.fixed.items() if n not in self.kept and conditions.parse(when).holds(self)}

    def add(self, sheets: list[Sheet]) -> None:
        """Take in what the sheets declare: each state's start or rule, each card's stages."""
        self.states.setdefault("away", 0)
        for sheet in sheets:
            for s in sheet["states"]:
                if "rule" in s:
                    self.rules[s["id"]] = s["rule"]
                    self.fixed |= {s["id"]: s["fixed"]} if "fixed" in s else {}
                else:
                    self.states.setdefault(s["id"], s.get("start", 0 if s["kind"] == "count" else None))
            self.whens.update((b["id"], b["when"]) for b in sheet["beats"])
            for c in sheet["play"]:
                self.full[c["id"]] = c["stages"] or 0
