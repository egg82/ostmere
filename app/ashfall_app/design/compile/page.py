"""The records the page alone reads, and the roster."""
from collections import Counter
from typing import Any

from ..conditions import ALWAYS, Case, Cases, Condition
from ..ids import PersonId
from ..records import Screen
from .census import DROPPED
from .source import Json, Source

KEYS = {"people": "person", "pages": "place", "pictures": "picture", "handover": "name", "sum-names": "name"}
KINDS = ("scene", "people", "screen", "spots", "pictures", "pieces", "ui-words", "pages", "handover", "sum-names")
WHENS = ("when", "opens")
NAMES = {"screen": ("same_as", "ends", "keeps"), "scene": ("takes_over",)}
"""Fields that name records of the same kind."""


class Pages:
    def __init__(self, src: Source) -> None:
        self.src = src
        self.count = {kind: Counter(r[KEYS.get(kind, "id")] for _, r in src.rows[kind]) for kind in KINDS}

    def ident(self, kind: str, at: str, name: str) -> str:
        """With its stretch where two stretches share it."""
        return f"{at}/{name}" if kind in NAMES and self.count[kind][name] > 1 else name

    def names(self, kind: str, at: str, name: str) -> str:
        stretch, slash, bare = name.rpartition("/")
        where = [s for s, r in self.src.rows[kind] if r["id"] == bare and (not slash or s == stretch)]
        if len(where) > 1 and at in where:
            where = [at]
        if len(where) != 1:
            raise ValueError(f"{name} names {len(where)} records")
        return self.ident(kind, where[0], bare)

    def screen(self, kind: str, at: str, r: Json) -> Screen:
        key = KEYS.get(kind, "id")
        dropped = {p.split(".")[0] for p in DROPPED.get(kind, {}) if "." not in p} | {key, *WHENS}
        when: Condition = ALWAYS if kind == "spots" else self.src.when(r.get("when", r.get("opens")))
        fields = {k: self.field(kind, at, k, v) for k, v in r.items() if k not in dropped}
        name = f"{r['kind']}:{r[key]}" if kind == "ui-words" else self.ident(kind, at, r[key])
        return Screen(kind, name, self.src.opened(at, when) if at else when, fields)

    def field(self, kind: str, at: str, key: str, value: Any) -> object:
        if key in NAMES.get(kind, ()):
            several: list[str] = value if isinstance(value, list) else []
            return tuple(self.names(kind, at, n) for n in several) if isinstance(value, list) else self.names(kind, at, str(value))
        if kind == "scene" and key == "until":
            return self.src.when(str(value))
        return self.plain(kind, key, value)

    def plain(self, kind: str, key: str, value: Any) -> object:
        """Lists as tuples, and a list of {"when", key} as cases."""
        if isinstance(value, dict):
            parts: Json = value
            return {k: self.plain(kind, k, v) for k, v in parts.items() if f"{key}.{k}" not in DROPPED.get(kind, {})}
        if isinstance(value, list):
            listed: list[Any] = value
            if listed and isinstance(listed[0], dict) and "when" in listed[0]:
                return self.src.cases(value, key, lambda v: v)
            return tuple(self.plain(kind, key, v) for v in listed)
        return value

    def all(self) -> tuple[Screen, ...]:
        made = {kind: [s for _, s in self.src.each(kind, lambda at, r, kind=kind: self.screen(kind, at, r))] for kind in KINDS}
        made["people"] = [self.screen("people", at, r) for at, r in self.latest()]
        return tuple(s for kind in KINDS for s in made[kind])

    def latest(self) -> list[tuple[str, Json]]:
        """People's records in the order they are tried: the latest stretch's first."""
        return sorted(self.src.rows["people"], key=lambda row: -self.src.stretches[row[0]].order)

    def roster(self) -> dict[PersonId, Cases[bool]]:
        out: dict[PersonId, list[Case[bool]]] = {PersonId(r["person"]): [] for _, r in self.src.rows["people"]}
        for at, r in self.latest():
            out[PersonId(r["person"])].append(Case(self.src.opened(at, self.src.when(r["when"])), r["day"] is not None))
        return {person: tuple(cases) for person, cases in out.items()}
