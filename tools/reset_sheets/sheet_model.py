"""Load the build sheets into plain records, in story order, and keep a run's state over them."""
from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import dataclass, field, fields, replace
from fractions import Fraction
from functools import cached_property, partial
from pathlib import Path
from typing import Any

import sheet_conditions as conditions
from sheet_memo import CLOCK, Listed, Memo, Name, Told, names

Record = dict[str, Any]
Value = str | int | bool | list[str] | None
ROOT = Path(__file__).resolve().parents[2] / "content/reset/sheets"
FILES = ("states", "beats", "offers", "play", "lines", "people", "scene", "screen", "rates", "crews")
OPENING = "i-0"
OWN = ("opens", "thresholds", "needs", "carried")
"""The files that only the opening has."""
LENT = ("ui-words", "sums", "targets")
"""The lists for every stretch that the opening brings lines of its own to."""
ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5}
TALK = ("chatter", "nag", "journal", "screen")
"""The slots of the daily talk that a later stretch can close."""
LAST = {"the-close": (5, 100), "after-the-ending": (6, 0)}
"""The folders not named for an act and a number."""
READ_AS = {"states": "state", "kept": "state", "stages": "stage", "full": "stage", "sent": "sent", "effort": "effort", "asked": "open", "at": "at"}
"""The fields of a run that conditions read by name, and the part of the run each is."""


def record(line: str) -> Record:
    """One line of a sheet. A fraction written as "2/3" is the number it stands for, but a blank's `example` is text."""
    return json.loads(line, object_hook=lambda o: {k: v if k == "example" else _number(v) for k, v in o.items()})


def _number(value: Any) -> Any:
    return float(Fraction(value)) if isinstance(value, str) and re.fullmatch(r"\d+/[1-9]\d*", value) else value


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
                    out.append(record(line))
                except json.JSONDecodeError as e:
                    raise SystemExit(f"{path}:{n}: {e}") from e
    return out


def load(root: Path, upto: str | None = None) -> list[Sheet]:
    """Every sheet under `root` in story order, stopping after `upto`."""
    sheets: list[Sheet] = []
    for folder in sorted((p.parent for p in root.glob("*/stretch.json")), key=lambda p: story_order(p.name)):
        head = json.loads((folder / "stretch.json").read_text(encoding="utf-8"))
        sheets.append(Sheet(folder.name, head, {k: _jsonl(folder, k) for k in (*FILES, *OWN)}))
        if folder.name == upto:
            break
    if not sheets:
        raise SystemExit(f"no sheets under {root}")
    return sheets


def renamed(sheets: list[Sheet]) -> dict[str, str]:
    """The cards that a later stretch has again under an opening card's id, and the name the game gives the later one, by the
    opening's `share` row (app/ashfall_app/design/compile/carried.py)."""
    return {r["id"]: r["to"] for s in sheets for r in s["carried"]
            if r["keeps"] == "share" and any(c["id"] == r["id"] for later in sheets if later.id != s.id for c in later["play"])}


def played(sheets: list[Sheet]) -> list[Sheet]:
    """The sheets that `play` and the random players begin in: without the opening, which app/tests/game/opening holds second by second against the old game's recording. What it hands over is in i-1's handover.jsonl."""
    after = [s for s in sheets if s.id != OPENING]
    return [Sheet(after[0].id, after[0].head | {"opens": "always"}, after[0].records), *after[1:]]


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

    @cached_property
    def memo(self) -> Memo:
        return Memo()

    def __setattr__(self, name: str, value: Any) -> None:
        """Every field a condition reads tells the memo when it changes, whether it is written to or replaced."""
        if name in READ_AS:
            tell = partial(self.memo.changed, READ_AS[name])
            for changed in {**getattr(self, name, {}), **value}:
                tell(changed)
            value = Told(value.items(), tell)
        elif name in ("seen", "visited"):
            value = Listed(value, partial(self.memo.changed, "seen") if name == "seen" else lambda _: self.memo.changed(*CLOCK))
            self.memo.clear()
        elif name == "said":
            value = Listed(value)
        elif name in ("rules", "whens"):
            value = Told(value.items(), lambda _: self.memo.clear())
            self.memo.clear()
        elif name == "day":
            self.memo.changed(*CLOCK)
        super().__setattr__(name, value)

    def __reduce__(self) -> tuple[Any, ...]:
        return Run, tuple(getattr(self, f.name) for f in fields(self))

    def value(self, kind: str, name: str) -> Value:
        if kind == "state":
            if name in self.kept:
                return self.kept[name]
            return self.derived(kind, name) if name in self.rules else self.states.get(name)
        if kind == "seen":
            return name in self.seen
        if kind == "waits":
            return self.derived(kind, name)
        if kind in ("days", "visited"):
            day, count = self.at.get(name, (None, 0))
            return None if day is None else int(self.day - day) if kind == "days" else len(self.visited) - count
        if kind == "sign":
            return self.since_sign(name)
        if kind == "open":
            return name in self.asked
        if kind in ("sent", "party"):
            sent = self.sent.get(name, [])
            return sent if kind == "sent" else len(sent)
        stage = self.stages.get(name, 0)
        return {"begun": stage > 0 or bool(self.sent.get(name) or self.effort.get(name)), "stage": stage, "done": 0 < self.full.get(name, 0) <= stage}[kind]

    def since_sign(self, scene: str) -> int | None:
        """Days since a season's sign, no further than the day after the last one the player looked in on before today (EN63)."""
        if scene not in self.at:
            return None
        told, today = self.at[scene][0], int(self.day)
        looked_in = max((day for day in self.visited if day < today), default=int(told))
        return min(int(self.day - told), looked_in + 1 - int(told))

    def derived(self, kind: str, name: str) -> Value:
        """What a rule gives now, or whether a scene is waiting."""
        key: Name = (kind, name)
        if key in self.memo.answers:
            return self.memo.answers[key]
        if kind == "waits":
            when = self.whens[name]
            return self.memo.keep(key, name not in self.seen and self.truth(when), lambda: [("seen", name), *names(when)])
        rule = self.rules[name]
        gives = next((r["value"] for r in rule if self.truth(r["when"])), None)
        return self.memo.keep(key, gives, lambda: [n for r in rule for n in names(r["when"])])

    def truth(self, when: str) -> bool:
        """Whether a condition holds now."""
        got: bool | None = self.memo.answers.get(when)
        return self.memo.keep(when, conditions.parse(when).holds(self), lambda: names(when)) if got is None else got

    def mark(self, name: str) -> None:
        if name not in self.at:
            self.at[name] = (self.day, len(self.visited))

    def put(self, sets: Record) -> None:
        """Store what a beat, an answer or an outcome sets. "+1" adds to a count."""
        for name, value in sets.items():
            adds = isinstance(value, str) and value[:1] in "+-" and value[1:].isdigit()
            self.states[name] = int(str(self.states.get(name) or 0)) + int(value) if adds else value
        self.settle()

    def settle(self) -> None:
        """Keep every rule whose `fixed` has come to hold, all of them as they stand at the same moment."""
        come = {n: self.value("state", n) for n, when in self.fixed.items() if n not in self.kept and self.truth(when)}
        for name, value in come.items():
            self.kept[name] = value

    def forget(self, states: list[str], scene: str) -> None:
        """These states are as they were before anything set or fixed them, and the scene has only just played."""
        for name in states:
            self.kept.pop(name, None)
            if name not in self.rules:
                self.states[name] = None
        self.at[scene] = (self.day, len(self.visited))
        self.settle()

    def add(self, sheets: list[Sheet]) -> None:
        """Take in what the sheets declare: each state's start or rule, each card's stages."""
        start: dict[str, Value] = {"away": 0, "just_back": False}
        for sheet in sheets:
            for s in sheet["states"]:
                if "rule" in s:
                    self.rules[s["id"]] = s["rule"]
                    self.fixed |= {s["id"]: s["fixed"]} if "fixed" in s else {}
                else:
                    start.setdefault(s["id"], s.get("start", 0 if s["kind"] == "count" else None))
            for b in sheet["beats"]:
                self.whens[b["id"]] = b["when"]
            for c in sheet["play"]:
                self.full[c["id"]] = c["stages"] or 0
        for name in start:
            if name not in self.states:
                self.states[name] = start[name]
        self.memo.clear()


def shared(root: Path, stem: str) -> list[Record]:
    """Every record of a list that stands beside the stretches' folders, in one file or split into `<stem>-1.jsonl` and so on."""
    paths = sorted([*root.glob(f"{stem}.jsonl"), *root.glob(f"{stem}-*.jsonl")])
    paths += [p for p in (root / OPENING / f"{stem}.jsonl",) if stem in LENT and p.exists()]
    if not paths:
        raise FileNotFoundError(f"no {stem}.jsonl in {root}")
    return [json.loads(line) for path in paths for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
