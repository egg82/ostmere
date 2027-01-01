"""The records the page alone reads, and the roster."""
from collections import Counter
from collections.abc import Sequence
from functools import cached_property
from typing import Any

from ...engine.core.ids import CardId
from ..conditions import ALWAYS, Atom, Case, Cases, Condition, Fact, Join, Op
from ..effects import CardTarget, PersonTarget
from ..ids import EffectId, PersonId, StretchId
from ..records import Company, PieceTarget, Screen
from ..sides import NOBODY, TOWN, told
from .census import DROPPED
from .source import Json, Source, both, is_list, is_record

KEYS = {"people": "person", "pages": "place", "pictures": "picture", "handover": "name", "sum-names": "name", "poses": "person", "scenes": "record", "files": "piece"}
KINDS = ("scene", "people", "screen", "spots", "pictures", "pieces", "ui-words", "pages", "handover", "sum-names", "poses", "scenes", "files")
WHENS = ("when", "opens")
CONDITIONS = {("scene", "until"), ("pictures", "ash"), ("spots", "closed")}
SAID = {"views": "size", "reached": "text", "became": "text"}
"""What each case of a list says, where that isn't the list's own word."""
NAMES = {"screen": ("same_as", "ends", "keeps"), "scene": ("takes_over",)}
"""Fields that name records of the same kind."""
STANDS = {"people": ("day.with", "day.idle", "night.with", "night.idle"), "scene": ("with", "idle"), "spots": ("instead",)}
"""Fields that Screen has a typed field for."""
WHERE = {"isabella": "pair_at"}
"""Whoever's place is kept by a state that isn't `<person>_is`."""


def expanded(records: Sequence[Screen], at: int, side: str, field: str) -> Cases[str | None]:
    """One side of the record at `at` as cases, `before` written out. It grows fast down a long run of `before`, so it is only
    for the few whom no state places; the game walks down instead (game/town/figures.py)."""
    below, own = told(records[at], side, field)
    if below is None:
        return own
    down = (Case(both(records[j].when, c.when), c.value)
            for j in range(at + 1, len(records)) for c in expanded(records, j, below, field))
    return (*down, NOBODY)


def _parts(when: Condition) -> tuple[Condition, ...]:
    """Its conjuncts, so that "the stretch has opened" stays one of a case's own."""
    return when.parts if isinstance(when, Join) and when.every else (when,)


def sum_of(src: Source, fill: str) -> str:
    """The sum that a fill which is its own comes to: a choice is said by its word."""
    return f"say:{fill}" if any(r["id"] == fill and r["kind"] == "choice" for _, r in src.rows["states"]) else fill


class Pages:
    def __init__(self, src: Source) -> None:
        self.src = src
        self.count = {kind: Counter(r[KEYS.get(kind, "id")] for _, r in src.rows.get(kind, ())) for kind in KINDS}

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
        name = f"{r['kind']}:{str(r[key]).removeprefix(r['kind'] + ':')}" if kind == "ui-words" else self.names("scene", at, r[key]) if kind == "scenes" else self.ident(kind, at, r[key])
        sides: dict[str, Json] = {"": r} if kind == "scene" else {s: r[s] for s in ("day", "night") if r[s]} if kind == "people" else {}
        return Screen(kind, name, self.src.opened(at, when, name=r["id"] if kind == "scene" else "") if at else when, fields, StretchId(at),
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

    def rate(self, name: str) -> EffectId:
        """A rate that `fire_of` names, by its stretch and its id."""
        if all(name != f"{s}/{r['id']}" for s, r in self.src.rows.get("rates", ())):
            raise ValueError(f"no rate {name}")
        return EffectId(name)

    def field(self, kind: str, at: str, key: str, value: Any) -> object:
        if (kind, key) == ("ui-words", "fills"):
            return {blank: sum_of(self.src, fill) for blank, fill in value.items()}
        if key == "fire_of":
            return tuple(self.rate(str(n)) for n in value)
        if key in NAMES.get(kind, ()):
            return tuple(self.names(kind, at, str(n)) for n in value) if is_list(value) else self.names(kind, at, str(value))
        if (kind, key) in CONDITIONS:
            return self.src.when(str(value))
        return self.plain(kind, key, value)

    def plain(self, kind: str, key: str, value: Any) -> object:
        """Lists as tuples, and a list of {"when", key} as cases."""
        if is_record(value):
            return {k: self.plain(kind, k, v) for k, v in value.items() if f"{key}.{k}" not in (*DROPPED.get(kind, {}), *STANDS.get(kind, ()))}
        if is_list(value):
            if value and is_record(value[0]) and "when" in value[0]:
                return self.src.cases(value, "state" if kind == "scenes" else SAID.get(key, key), lambda v: tuple(v) if is_list(v) else v)
            return tuple(self.plain(kind, key, v) for v in value)
        return value

    def all(self) -> tuple[Screen, ...]:
        made = {kind: [s for _, s in self.src.each(kind, lambda at, r, kind=kind: self.screen(kind, at, r))] for kind in KINDS}
        made["people"] = list(self.people)
        return tuple(s for kind in KINDS for s in made[kind])

    @cached_property
    def people(self) -> tuple[Screen, ...]:
        """People's records in the order they are tried: the latest stretch's first."""
        rows = sorted(self.src.rows["people"], key=lambda row: -self.src.stretches[row[0]].order)
        return tuple(self.screen("people", at, r) for at, r in rows)

    def roster(self) -> dict[PersonId, Cases[bool]]:
        """Whether each is in town: what a state that places them says, else whether the first record that holds has them
        by day at a spot in one of the town's pictures. A stretch that is over takes its records away, never the people."""
        states = {r["id"] for _, r in self.src.rows["states"]}
        drawn = {r["id"]: r["picture"] in TOWN for _, r in self.src.rows["spots"]}
        theirs: dict[PersonId, list[Screen]] = {PersonId(r["person"]): [] for _, r in self.src.rows["people"]}
        for record in self.people:
            theirs[PersonId(record.id)].append(record)
        out: dict[PersonId, Cases[bool]] = {}
        for person, records in theirs.items():
            state = WHERE.get(person, f"{person}_is")
            if state in states:
                out[person] = (Case(both(Atom(Fact.OPENED, records[-1].stretch), Atom(Fact.STATE, state, Op.IS, "town")), True),)
                continue
            out[person] = tuple(Case(both(*_parts(record.when), c.when), c.value is not None and drawn[c.value])
                                for at, record in enumerate(records) for c in expanded(records, at, "day", "spot"))
        return out
