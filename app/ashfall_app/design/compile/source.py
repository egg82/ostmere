"""The sheets in story order, and what every compiler of one kind shares: parsed conditions, stretch gates and problems."""
import json
import re
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any, TypeGuard

from ...engine.core.ids import CardId, OfferId, StoreId
from ..conditions import ALWAYS, Atom, Case, Cases, Condition, Fact, Join, Not
from ..effects import Bound
from ..ids import EffectId, StateId, StretchId
from ..parse import parse
from ..records import Close, Move, Stretch
from ..targets import Targets, exact, names

type Json = dict[str, Any]
type Row = tuple[str, Json]
"""A record and its stretch, "" for a file that serves them all."""

PATH = re.compile(r"(?:(?P<stretch>[^/]+)/)?(?P<kind>[a-z-]+?)(?:-(?P<n>\d+))?\.jsonl?$")
ACTS = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5}
LAST = {"the-close": (5, 100), "after-the-ending": (6, 0)}
PARTS = {"all": exact(1), "half": exact("1/2")}


def story_order(stretch: str) -> tuple[int, int]:
    act, _, number = stretch.partition("-")
    return LAST[stretch] if stretch in LAST else (ACTS[act], int(number))


def read(files: Mapping[str, str]) -> dict[str, list[Row]]:
    """Every record by kind of file: by stretch in story order, then file, then line. A file of no known name is a fault."""
    found: list[tuple[tuple[int, int], int, str, str, str]] = []
    for path, text in files.items():
        hit = PATH.fullmatch(path)
        if hit is None:
            raise ValueError(f"{path}: not a sheet's name")
        at = hit["stretch"] or ""
        found.append((story_order(at) if at else (0, 0), int(hit["n"] or 0), hit["kind"], at, text))
    out: dict[str, list[Row]] = {}
    for _, _, kind, at, text in sorted(found):
        rows = [text] if kind == "stretch" else [line for line in text.splitlines() if line.strip()]
        out.setdefault(kind, []).extend((at, json.loads(line)) for line in rows)
    return out


def is_list(value: object) -> TypeGuard[list[Any]]:
    return isinstance(value, list)


def is_record(value: object) -> TypeGuard[Json]:
    return isinstance(value, dict)


def both(*parts: Condition) -> Condition:
    """All of them hold. One that always does is left out."""
    kept = tuple(p for p in parts if p != ALWAYS)
    return kept[0] if len(kept) == 1 else Join(True, kept)


@dataclass
class Source:
    rows: dict[str, list[Row]]
    targets: Targets
    problems: list[str] = field(default_factory=list[str])
    parsed: dict[str, Condition] = field(default_factory=dict[str, Condition])
    stretches: dict[str, Stretch] = field(default_factory=dict[str, Stretch])
    shut: dict[str, list[Condition]] = field(default_factory=dict[str, list[Condition]])
    """What a later stretch's `closes` adds to a question or a card (EN34)."""
    quiet: dict[str, list[Condition]] = field(default_factory=dict[str, list[Condition]])
    """The same for a stretch's daily talk."""
    hushed: dict[str, list[Condition]] = field(default_factory=dict[str, list[Condition]])
    """That no later stretch's `hushes` state holds, for a stretch's scenes (EN12)."""
    silence: list[Condition] = field(default_factory=list[Condition])
    """That no stretch's does, for the town's daily talk (EN12)."""
    over: dict[str, Condition] = field(default_factory=dict[str, Condition])
    """That a stretch with a carried.jsonl hasn't ended: nothing of it takes part after that."""
    outlives: dict[tuple[str, str], Condition] = field(default_factory=dict[tuple[str, str], Condition])
    """What stands in place of that for a card or rate that goes on, and for the word that such a rate is shown as."""
    kinds: dict[str, str] = field(default_factory=dict[str, str])
    """Each state's kind."""

    def __post_init__(self) -> None:
        for order, (at, r) in enumerate(self.rows["stretch"]):
            self.stretches[at] = Stretch(StretchId(at), order, story_order(at)[0], self.when(r["opens"]), self.when(r["ends"]),
                                         tuple(self._close(c) for c in r.get("closes", ())), r.get("drops_waiting", False),
                                         self.when(r["second_day"]) if "second_day" in r else None)
            for entry in r.get("closes", ()):
                bar = Not(self.when(entry["when"]))
                for name in (*entry.get("offers", ()), *entry.get("cards", ())):
                    self.shut.setdefault(name, []).append(bar)
                for name in entry.get("talk", ()):
                    self.quiet.setdefault(name, []).append(bar)
        for at, r in self.rows.get("carried", ()):
            self.over[at] = Not(self.stretches[at].ends)
            if "until" in r:
                self.outlives[at, r["id"]] = Not(self.when(r["until"]))
        self._words_outlive()
        self.kinds = {r["id"]: r["kind"] for _, r in self.rows["states"]}
        for at, r in self.rows["states"]:
            if r.get("hushes"):
                quiet = Not(Atom(*(self._state(r["id"]))))
                self.silence.append(quiet)
                for older in self.stretches.values():
                    if older.order < self.stretches[at].order:
                        self.hushed.setdefault(older.id, []).append(quiet)

    def _words_outlive(self) -> None:
        """A word goes on while any rate shown as it does."""
        lasting: dict[tuple[str, str], list[Condition]] = {}
        for at, r in self.rows.get("rates", ()):
            if (at, r["id"]) in self.outlives and "word" in r.get("shown_as", {}):
                lasting.setdefault((at, f"cause:{r['shown_as']['word']}"), []).append(self.outlives[at, r["id"]])
        self.outlives |= {word: untils[0] if len(untils) == 1 else Join(False, tuple(untils)) for word, untils in lasting.items()}

    def _close(self, entry: Json) -> Close:
        return Close(self.when(entry["when"]), tuple(OfferId(i) for i in entry.get("offers", ())),
                     tuple(CardId(i) for i in entry.get("cards", ())), tuple(StretchId(i) for i in entry.get("talk", ())))

    def _state(self, name: str) -> tuple[Any, str]:
        atom = self.when(name)
        assert isinstance(atom, Atom)
        return atom.fact, atom.name

    def when(self, text: str | None) -> Condition:
        """The same text gives the same tree, so the file holds it once and the game's answers are kept once."""
        words = "always" if text is None else text
        if words not in self.parsed:
            self.parsed[words] = parse(words)
        return self.parsed[words]

    def rate(self, at: str, name: str) -> EffectId:
        """A rate another record names, with its stretch. A bare id is one of the record's own sheet."""
        stretch, _, bare = name.rpartition("/")
        if all((stretch or at, bare) != (s, r["id"]) for s, r in self.rows["rates"]):
            raise ValueError(f"names a rate that isn't there: {name}")
        return EffectId(f"{stretch or at}/{bare}")

    def spot(self, name: str) -> str:
        """A spot in a picture."""
        if all(name != r["id"] or r["picture"] is None for _, r in self.rows["spots"]):
            raise ValueError(f"no spot in a picture is called {name}")
        return name

    def opened(self, at: str, when: Condition, *more: Condition, name: str = "") -> Condition:
        """With the stretch having opened joined: nothing of a stretch takes part before it (EN1). `name` is a card's, a rate's or a word's."""
        over = self.outlives.get((at, name), self.over.get(at))
        return both(Atom(Fact.OPENED, self.stretches[at].id), when, *more, *(() if over is None else (over,)))

    def cases[T](self, value: Any, key: str, make: Callable[[Any], T]) -> Cases[T]:
        """A value, or the sheets' list of {"when", key}, first match first."""
        listed = value if is_list(value) else []
        if listed and isinstance(listed[0], dict) and "when" in listed[0]:
            return tuple(Case(self.when(c["when"]), make(c[key])) for c in listed)
        return (Case(ALWAYS, make(value)),)

    def moves(self, record: Json) -> tuple[Move, ...]:
        """`gives`, then `takes`."""
        return tuple(self._move(g, key == "takes") for key in ("gives", "takes") for g in record.get(key, ()))

    def _move(self, g: Json, takes: bool) -> Move:
        inner = g.get("part")
        what = g["what"] if inner is None else inner["of"]
        rows = self.targets.rows.get(("gift", what)) or self.targets.rows.get(("of", what)) or [{"ids": [what]}]
        row = rows[0]
        store, amount = names(row, "ids")[0], g["amount"]
        self.targets.target("store", store)
        each = g.get("each")
        if each is not None and (self.kinds.get(each) != "count" or amount in PARTS):
            raise ValueError(f"each: {each!r} is no count, or the amount is a part of the store")
        if inner is not None and not (takes and amount in PARTS and inner["share"]):
            raise ValueError("`part` is only for a take of `all` or `half`, and names the rates that say how much is in it")
        return Move(self.when(g["when"]), StoreId(store), PARTS[amount] if amount in PARTS else exact(amount), takes,
                    amount in PARTS, exact(g.get("leaves", 0)), None if row.get("upto") is None else Bound(row["upto"]),
                    None if each is None else StateId(each),
                    () if inner is None else tuple(self.rate("", name) for name in inner["share"]))

    def each[T](self, kind: str, make: Callable[[str, Json], T]) -> Iterator[tuple[str, T]]:
        """Every record of a kind made, or a problem that names it."""
        for at, r in self.rows.get(kind, ()):
            name = str(r.get("id") or r.get("person") or r.get("crew") or r.get("place") or r.get("picture") or r.get("name") or r.get("state"))
            try:
                yield name, make(at, r)
            except (ValueError, KeyError, AssertionError, TypeError) as fault:
                self.problems.append(f"{at}/{name}: {type(fault).__name__} {fault}")

