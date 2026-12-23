"""The table of content/reset/sheets/targets-*.jsonl: what each word of an `acts` and a cost stands for. The compile step reads it
and the running game doesn't."""
import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from ..engine.core.ids import CardId, SkillId, StoreId
from .effects import (BillTarget, CardTarget, ConsumerTarget, CrewTarget, Event, Flow, Measured, PersonTarget, PlaceTarget,
                      SceneTarget, SkillTarget, StateTarget, StoreTarget, Target, Top)
from .ids import BeatId, BillId, ConsumerId, CrewId, PersonId, PlaceId, StateId

type Record = Mapping[str, Any]

UP = "game:up:"
"""The table's event for a state going up, ahead of the state's id."""


class UnknownTarget(ValueError):
    """A word with no row, or a row with an id no sheet has."""


def exact(amount: object) -> Fraction:
    """A sheet's number, or its text for one JSON can't hold, such as "2/3" (EN128). A float is read as it was written."""
    if isinstance(amount, bool) or not isinstance(amount, int | float | str | Fraction):
        raise ValueError(f"not a number: {amount!r}")
    return Fraction(repr(amount) if isinstance(amount, float) else amount)


def whole(amount: object) -> int:
    found = exact(amount)
    if found.denominator != 1:
        raise ValueError(f"not a whole number: {amount!r}")
    return int(found)


@dataclass(frozen=True)
class Reach:
    """What one word came to. `when` holds conditions as the sheets write them, any of which may hold."""

    targets: tuple[Target, ...] = ()
    when: tuple[str, ...] = ()
    kind: str = "none"


@dataclass(frozen=True)
class Known:
    """Every id a target may name, by the table's kind. A name that starts with `game:` belongs to the economy."""

    ids: Mapping[str, frozenset[str]]
    crosses: tuple[str, ...]
    rolled: frozenset[str]
    streets: Mapping[str, str]


class Targets:
    def __init__(self, rows: Iterable[Record], known: Known) -> None:
        self.known = known
        self.rows: dict[tuple[str, str], list[Record]] = {}
        for row in rows:
            self.rows.setdefault((str(row["field"]), str(row["phrase"])), []).append(row)

    def row(self, field: str, phrase: str, rate: str = "", on: str = "") -> Record:
        """The one that names the rate, else the one that names the kind of thing, else the one that names neither."""
        rows = self.rows.get((field, phrase), [])
        for key, want in (("rates", rate), ("on", on)):
            for row in rows:
                if want in names(row, key):
                    return row
        for row in rows:
            if "rates" not in row and "on" not in row:
                return row
        raise UnknownTarget(f"no target for {field} {phrase!r}")

    def reach(self, field: str, phrase: str, rate: str = "", on: str = "") -> Reach:
        row = self.row(field, phrase, rate, on)
        kind, ids = str(row["kind"]), names(row, "ids")
        if kind == "when":
            return Reach(when=ids, kind=kind)
        if kind == "none":
            return Reach()
        if kind == "crosses":
            streets = self.skips(rate)
            cards = [c for c in self.known.crosses if self.known.streets.get(c) not in streets]
            ids = tuple(c for c in cards if "rolled" not in ids or c in self.known.rolled)
        elif kind == "tag":
            ids = tuple(card for tag in ids for card in names(self.row("tag", tag), "ids"))
        crossing = kind == "crosses" and field == "for"
        if kind in ("crosses", "tag"):
            kind = "card"
        if kind == "card" and not crossing:
            ids = tuple(dict.fromkeys(card for i in ids for card in (i, *self.also(i))))
        return Reach(tuple(self.target(kind, i) for i in ids), kind=kind)

    def also(self, card: str) -> tuple[str, ...]:
        """The cards that unpick this case (EN95)."""
        return tuple(i for row in self.rows.get(("also", card), []) for i in names(row, "ids"))

    def skips(self, rate: str) -> tuple[str, ...]:
        """Streets (EN93) or effects (EN127) that a rate leaves alone."""
        return tuple(i for row in self.rows.get(("skips", rate), []) for i in names(row, "ids"))

    def target(self, kind: str, name: str) -> Target:
        if kind == "event" and name.startswith(UP):
            state = name.removeprefix(UP)
            self.target("state", state)
            return Event(UP.removesuffix(":"), StateId(state))
        known = self.known.ids.get(kind)
        if known is not None and name not in known and not name.startswith("game:"):
            raise UnknownTarget(f"no {kind} {name!r}")
        if kind == "card":
            return CardTarget(CardId(name))
        return make(kind, name)


def make(kind: str, name: str) -> Target:
    match kind:
        case "store": return StoreTarget(StoreId(name))
        case "person": return PersonTarget(PersonId(name))
        case "crew": return CrewTarget(CrewId(name))
        case "skill": return SkillTarget(SkillId(name))
        case "place": return PlaceTarget(PlaceId(name))
        case "state": return StateTarget(StateId(name))
        case "scene": return SceneTarget(BeatId(name))
        case "bill": return BillTarget(BillId(name))
        case "consumer": return ConsumerTarget(ConsumerId(name))
        case "event": return Event(name)
        case "measured": return Measured(name)
        case "flow": return Flow(name)
        case _: raise UnknownTarget(f"unknown kind {kind!r}")


def top_of(row: Record) -> Top | None:
    return Top(names(row, "ids")[0]) if row["kind"] == "top" else None


def names(row: Record, key: str) -> tuple[str, ...]:
    found: list[object] = row.get(key) or []
    return tuple(str(x) for x in found)


def read_rows(text: str) -> list[Record]:
    return [json.loads(line) for line in text.splitlines() if line.strip()]
