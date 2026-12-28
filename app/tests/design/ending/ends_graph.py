"""What the sheets of some stretches can ever make true, as a graph of what each record waits for and what it gives.

Every `!`, `!=`, `<` and `<=` is taken as true. So a thing found unreachable has no way at all, and a way that something
closes for good (a death, a `when` that latches false, a price nobody can pay) is not seen here."""
from collections.abc import Collection, Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from ashfall_app.design.compile.source import is_record
from ashfall_app.design.conditions import Atom, Condition, Fact, Join, Not, Op, atoms_of
from ashfall_app.design.parse import parse

type Rows = Mapping[str, list[tuple[str, dict[str, Any]]]]
type Given = tuple[Any, ...]
"""("seen", beat), ("stage", card, n), ("val", state, value) and so on."""


@dataclass(frozen=True)
class Node:
    at: str
    gates: tuple[Condition, ...]
    need: tuple[Given, ...]
    gives: tuple[Given, ...]


KEYS = {Fact.SEEN: "seen", Fact.WAITS: "waits", Fact.OPEN: "open", Fact.BEGUN: "card", Fact.SENT: "card",
        Fact.PARTY: "card", Fact.DONE: "done", Fact.STAGE: "stage"}
COUNTED = (Fact.DAYS, Fact.VISITED, Fact.SIGN)


def _watched(atom: Atom) -> Given | None:
    """What has to be there before the atom can hold, or None where nothing has to."""
    if atom.op in (Op.IS_NOT, Op.UNDER, Op.AT_MOST):
        return None
    if atom.fact is Fact.STATE:
        return None if atom.name in ("away", "just_back") else ("val", atom.name)
    if atom.fact in COUNTED:
        return None if atom.name == "start" else ("happened", atom.name)
    if atom.fact is Fact.STAGE:
        assert isinstance(atom.against, int)
        return "stage", atom.name, atom.against + (atom.op is Op.OVER)
    return KEYS[atom.fact], atom.name


def _value_fits(atom: Atom, value: object) -> bool:
    if value == "+":
        return True
    if atom.op is Op.TRUE:
        return value not in (None, False, 0)
    if atom.op is Op.IS:
        return str(value) == atom.against
    assert isinstance(atom.against, int) and isinstance(value, int | str)
    return int(value) >= atom.against + (atom.op is Op.OVER)


def _holds(when: Condition, have: set[Given], values: Mapping[str, set[object]]) -> bool:
    if isinstance(when, Join):
        return (all if when.every else any)(_holds(part, have, values) for part in when.parts)
    if isinstance(when, Not):
        return True
    key = _watched(when)
    if key is not None and key[0] == "val":
        return any(_value_fits(when, v) for v in values.get(when.name, ()))
    return key is None or key in have


class Graph:
    def __init__(self, rows: Rows, stretches: tuple[str, ...]) -> None:
        self.nodes: dict[str, Node] = {}
        self.start: list[Given] = []
        self.ends: dict[str, Condition] = {}
        own = {kind: [(at, r) for at, r in found if at in stretches] for kind, found in rows.items()}
        heads = {at: r for at, r in own["stretch"]}
        beats = {r["id"] for _, r in own["beats"]}
        for n, at in enumerate(stretches):
            self.ends[at] = parse(heads[at]["ends"])
            self._add(f"opens:{at}", at, [heads[at]["opens"] if n else "always"], [], [("opened", at)])
        for at, r in own["states"]:
            self._state(at, r)
        for at, r in own["beats"]:
            self._beat(at, r)
        for at, r in own["offers"]:
            self._offer(at, r)
        for at, r in own["play"]:
            self._card(at, r)
        for at, r in own["lines"]:
            if r.get("sets"):
                seen = [("seen", r["in"])] if r["in"] in beats else []
                self._add(f"line:{r['id']}", at, [r["when"]], seen, _sets(r["sets"]))
        self.watchers: dict[Given, list[str]] = {}
        for name, node in self.nodes.items():
            keys = {_watched(a) for gate in node.gates for a in atoms_of(gate)} | set(node.need)
            for key in keys - {None}:
                assert key is not None
                self.watchers.setdefault(key, []).append(name)

    def _add(self, name: str, at: str, gates: Iterable[str], need: Iterable[Given], gives: Iterable[Given]) -> None:
        assert name not in self.nodes, name
        opened = () if name.startswith("opens:") else (("opened", at),)
        self.nodes[name] = Node(at, tuple(map(parse, gates)), (*opened, *need), tuple(gives))

    def _state(self, at: str, r: dict[str, Any]) -> None:
        name = r["id"]
        if r.get("start") not in (None, False):
            self.start.append(("val", name, r["start"]))
        for n, rule in enumerate(r.get("rule", ())):
            self._add(f"rule:{name}:{n}", at, [rule["when"]], [], _sets({name: rule["value"]}))
        if "nightly" in r:
            self._add(f"nightly:{name}", at, [r["nightly"]["when"]], [], [("val", name, True)])
        if r.get("odd"):
            self._add(f"odd:{name}", at, [], [], [("val", name, v) for v in r.get("values") or [True]])

    def _beat(self, at: str, r: dict[str, Any]) -> None:
        card, _, stage = r["lands"].removeprefix("card:").partition("@")
        need = [("stage", card, int(stage))] if stage else []
        self._add(f"beat:{r['id']}", at, [r["when"]], need, [("seen", r["id"]), ("happened", r["id"]), *_sets(r["sets"])])
        self._add(f"waits:{r['id']}", at, [r["when"]], [], [("waits", r["id"])])

    def _offer(self, at: str, r: dict[str, Any]) -> None:
        name = r["id"]
        answered, asked = ("answered", name), [("open", name)]
        self._add(f"offer:{name}", at, [r["when"]], [], [("open", name), ("happened", name)])
        for a in r["answers"]:
            when = a.get("when", "always")
            when = when if isinstance(when, str) else "|".join(f"({w['when']})" for w in when)
            self._add(f"answer:{name}={a['id']}", at, [when], asked, [answered, *_sets(a["sets"])])
        if r["left"]:
            self._add(f"left:{name}", at, [], asked, [answered, *_sets(r["left"]["sets"])])
        change: dict[str, Any] = r["change"] or {"answers": []}
        for a in change["answers"]:
            self._add(f"change:{name}>{a['id']}", at, [change["until"]], [answered], _sets(a["sets"]))

    def _card(self, at: str, r: dict[str, Any]) -> None:
        name = r["id"]
        self._add(f"card:{name}", at, [r["when"]], [], [("card", name)])
        have, last = ("card", name), r["stages"] or 1
        for stage in range(1, last + 1):
            gates = [w["until"] for w in r.get("needs", ()) if w["stage"] == stage]
            done = [("done", name), ("happened", name)] if stage == last else []
            self._add(f"stage:{name}@{stage}", at, gates, [have], [("stage", name, stage), *done])
            have = ("stage", name, stage)
        for n, mark in enumerate(r.get("marks", ())):
            self._add(f"mark:{name}:{n}", at, [mark["when"]], [("done", name)], _sets(mark["sets"]))
        for x in r.get("outcomes", ()):
            self._add(f"outcome:{name}={x['id']}", at, [x.get("when", "always")], [("done", name)], _sets(x.get("sets", {})))
        settings: Any = r.get("setting") or []
        each: list[dict[str, Any]] = [settings] if "state" in settings else settings
        for s in each:
            values: list[object] = []
            for e in s["values"]:
                values += e["values"] if is_record(e) else [e]
            self._add(f"setting:{name}:{s['state']}", at, [], [("card", name)], [("val", s["state"], v) for v in values])

    def lost(self, without: Collection[str] = ()) -> list[str]:
        """The stretches whose `ends` can't come to hold when the nodes `without` never happen."""
        have: set[Given] = set()
        values: dict[str, set[object]] = {}
        done: set[str] = set(without)
        todo = list(self.nodes)

        def give(fact: Given) -> None:
            if fact[0] == "val":
                values.setdefault(fact[1], set()).add(fact[2])
                todo.extend(self.watchers.get(("val", fact[1]), ()))
            elif fact not in have:
                have.add(fact)
                todo.extend(self.watchers.get(fact, ()))

        for fact in self.start:
            give(fact)
        while todo:
            name = todo.pop()
            node = self.nodes[name]
            if name not in done and all(x in have for x in node.need) and all(_holds(g, have, values) for g in node.gates):
                done.add(name)
                for fact in node.gives:
                    give(fact)
        return [at for at, ends in self.ends.items() if not _holds(ends, have, values)]

    def one_way_only(self) -> Iterator[tuple[str, frozenset[str]]]:
        """Each answer (or going past) and each outcome, with the others of its question or card: what is left out if only
        it ever happens."""
        groups: dict[str, list[str]] = {}
        for name in self.nodes:
            kind, _, rest = name.partition(":")
            if kind in ("answer", "left"):
                groups.setdefault(rest.partition("=")[0], []).append(name)
            elif kind == "outcome":
                groups.setdefault(f"card {rest.partition('=')[0]}", []).append(name)
        for group in groups.values():
            for one in group:
                yield one, frozenset(group) - {one}


def _sets(sets: Mapping[str, object]) -> list[Given]:
    """A `sets` as what it gives. "+1" counts up to anything, and null clears, which gives nothing."""
    return [("val", name, "+" if isinstance(v, str) and v.startswith("+") else v) for name, v in sets.items() if v is not None]
