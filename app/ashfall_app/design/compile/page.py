"""The records the page alone reads, and the roster."""
from collections import Counter
from typing import Any

from ...engine.core.ids import CardId
from ..conditions import ALWAYS, Atom, Case, Cases, Condition, Fact, Op
from ..effects import CardTarget, PersonTarget
from ..ids import PersonId, StretchId
from ..records import Company, PieceTarget, Screen
from .census import DROPPED
from .source import Json, Source, is_list, is_record

KEYS = {"people": "person", "pages": "place", "pictures": "picture", "handover": "name", "sum-names": "name"}
KINDS = ("scene", "people", "screen", "spots", "pictures", "pieces", "ui-words", "pages", "handover", "sum-names")
WHENS = ("when", "opens")
NAMES = {"screen": ("same_as", "ends", "keeps"), "scene": ("takes_over",)}
"""Fields that name records of the same kind."""
STANDS = {"people": ("day.with", "day.idle", "night.with", "night.idle"), "scene": ("with", "idle"), "spots": ("instead",)}
"""Fields that Screen has a typed field for."""
WHERE = {"isabella": "pair_at"}
"""Whoever's place is kept by a state that isn't `<person>_is`."""
TOWN = frozenset({"town", "hall", "cellar", "stream", "slope"})
"""The pictures that show the town, for anybody no state places."""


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
        dropped = {p for p in (*DROPPED.get(kind, {}), *STANDS.get(kind, ())) if "." not in p} | {key, *WHENS}
        when: Condition = ALWAYS if kind == "spots" else self.src.when(r.get("when", r.get("opens")))
        fields = {k: self.field(kind, at, k, v) for k, v in r.items() if k not in dropped}
        name = f"{r['kind']}:{r[key]}" if kind == "ui-words" else self.ident(kind, at, r[key])
        sides: dict[str, Json] = {"": r} if kind == "scene" else {s: r[s] for s in ("day", "night") if r[s]} if kind == "people" else {}
        return Screen(kind, name, self.src.opened(at, when) if at else when, fields, StretchId(at),
                      {s: self.company(at, there["with"]) for s, there in sides.items() if "with" in there},
                      {s: self.src.spot(there["idle"]) for s, there in sides.items() if "idle" in there},
                      self.src.cases(r["instead"], "spot", self.src.spot) if "instead" in r else ())

    def company(self, at: str, there: Json) -> Company:
        """`with` names exactly one."""
        (what, name), = there.items()
        if what == "piece":
            return PieceTarget(self.names("scene", at, name))
        kind, key = {"person": ("people", "person"), "card": ("play", "id")}[what]
        if all(name != r[key] for _, r in self.src.rows[kind]):
            raise ValueError(f"it can't go with {there}")
        return PersonTarget(PersonId(name)) if what == "person" else CardTarget(CardId(name))

    def field(self, kind: str, at: str, key: str, value: Any) -> object:
        if key in NAMES.get(kind, ()):
            return tuple(self.names(kind, at, str(n)) for n in value) if is_list(value) else self.names(kind, at, str(value))
        if kind == "scene" and key == "until":
            return self.src.when(str(value))
        return self.plain(kind, key, value)

    def plain(self, kind: str, key: str, value: Any) -> object:
        """Lists as tuples, and a list of {"when", key} as cases."""
        if is_record(value):
            return {k: self.plain(kind, k, v) for k, v in value.items() if f"{key}.{k}" not in (*DROPPED.get(kind, {}), *STANDS.get(kind, ()))}
        if is_list(value):
            if value and is_record(value[0]) and "when" in value[0]:
                return self.src.cases(value, key, lambda v: v)
            return tuple(self.plain(kind, key, v) for v in value)
        return value

    def all(self) -> tuple[Screen, ...]:
        made = {kind: [s for _, s in self.src.each(kind, lambda at, r, kind=kind: self.screen(kind, at, r))] for kind in KINDS}
        made["people"] = [self.screen("people", at, r) for at, r in self.latest()]
        return tuple(s for kind in KINDS for s in made[kind])

    def latest(self) -> list[tuple[str, Json]]:
        """People's records in the order they are tried: the latest stretch's first."""
        return sorted(self.src.rows["people"], key=lambda row: -self.src.stretches[row[0]].order)

    def roster(self) -> dict[PersonId, Cases[bool]]:
        """Whether each is in town: what a state that places them says, else whether the first record that holds has them
        by day at a spot in one of the town's pictures."""
        states = {r["id"] for _, r in self.src.rows["states"]}
        drawn = {r["id"]: r["picture"] in TOWN for _, r in self.src.rows["spots"]}
        out: dict[PersonId, list[Case[bool]]] = {PersonId(r["person"]): [] for _, r in self.src.rows["people"]}
        first = {PersonId(r["person"]): at for at, r in self.latest()}
        for person, cases in out.items():
            state = WHERE.get(person, f"{person}_is")
            if state in states:
                cases.append(Case(self.src.opened(first[person], Atom(Fact.STATE, state, Op.IS, "town")), True))
        placed = {person for person, cases in out.items() if cases}
        for at, r in self.latest():
            if r["person"] in placed:
                continue
            when = self.src.when(r["when"])
            spots = self.src.cases(r["day"]["spot"], "spot", lambda s: drawn[s]) if r["day"] else ()
            out[PersonId(r["person"])] += [*(Case(self.src.opened(at, when, c.when), c.value) for c in spots),
                                           Case(self.src.opened(at, when), False)]
        return {person: tuple(cases) for person, cases in out.items()}
