"""The four kinds of file that only the opening has, and the town's needs, each record as its sheet says it and as the catalogue does (test_catalogue_fidelity.py)."""
from collections.abc import Callable, Iterable
from typing import Any

import sheet_back as back
from sheet_said import condition, every, full, said

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import StateId
from ashfall_app.design.parts.town_needs import FiresOut, StoreEmpty, WorkedOut

type Rows = list[tuple[str, dict[str, Any]]]
type Pair = tuple[str, dict[str, Any], dict[str, Any]]


def gated(at: str, rows: Rows, text: str) -> Any:
    """A condition of the stretch's own, from when it opens until it ends."""
    ends = next(r["ends"] for name, r in rows if name == at)
    return every(("atom", f"opened:{at}"), condition(text), ("not", condition(ends)))


def carried(rows: Rows, made: Catalogue, _stretches: Rows) -> Iterable[Pair]:
    for (at, r), c in zip(rows, made.carried, strict=True):
        got = {"stretch": c.stretch, "keeps": c.keeps.value, "id": c.id, "to": c.to, "amount": c.amount, "back": list(c.back), "leaves": c.leaves,
               "until": c.until and back.when(c.until), "values": dict(c.values), "stands": c.stands}
        want = said("carried", {k: v for k, v in r.items() if k != "leaves"}) | {"stretch": at, "leaves": r.get("leaves")}
        yield f"{at}/{c.id}", full(want), full(got)


def thresholds(rows: Rows, made: Catalogue, _stretches: Rows) -> Iterable[Pair]:
    assert len(rows) == len(made.levels)
    for _, r in rows:
        level = made.levels[StateId(r["state"])]
        got = {"state": r["state"], "measures": level.measures.value, "of": level.of, "set": "at_most" if level.at_most else "at_least",
               "level": level.level, "ends": level.ends}
        yield r["state"], said("thresholds", r), full(got)


def opens(rows: Rows, made: Catalogue, _stretches: Rows) -> Iterable[Pair]:
    found = [("store", i, when) for i, when in made.opens.stores.items()] + [("skill", i, when) for i, when in made.opens.skills.items()]
    for (_, r), (kind, name, when) in zip(rows, found, strict=True):
        yield name, said("opens", r), full({"id": name, "kind": kind, "when": back.when(when)})


def needs(rows: Rows, made: Catalogue, stretches: Rows) -> Iterable[Pair]:
    for (at, r), n in zip(rows, made.needs, strict=True):
        fill, slows, told = n.fill, n.slows, n.told
        assert told
        got = {"need": n.store,
               "fill": fill and {"rate": fill.rate, "card": fill.card, "amount": fill.amount,
                                 "times": [{"when": back.when(c.when), "by": c.value} for c in fill.times]},
               "slows": slows and {"state": slows.state, "when": back.when(slows.when), "hands": slows.hands},
               "told": {"state": told.state, "opens": back.when(told.opens), "tone": told.tone.value}}
        want = said("needs", r)
        want["told"].pop("rate", None)   # its number is `times`, below
        want["told"]["opens"] = gated(at, stretches, r["told"]["opens"])
        if r["fill"] and r["fill"]["rate"]:
            want["fill"]["rate"] = f"{at}/{r['fill']['rate']}"
        if r["slows"]:
            want["slows"]["when"] = gated(at, stretches, r["slows"]["when"])
            assert told.times == want["slows"]["hands"]
        yield n.store, full(want), full(got)


def town_needs(rows: Rows, made: Catalogue, _stretches: Rows) -> Iterable[Pair]:
    for (_, r), n in zip(rows, made.town_needs, strict=True):
        on: list[dict[str, Any]] = []
        for entry in n.on:
            brought: dict[str, Any]
            match entry.brought:
                case FiresOut(count, of):
                    brought = {"out": count, "of": list(of)}
                case StoreEmpty(store):
                    brought = {"empty": store}
                case WorkedOut(hours):
                    brought = {"worked": hours}
            on.append(brought | {"slows": entry.slows, "when": back.when(entry.when)})
        want = said("town-needs", r)
        want["on"] = [e | {"when": condition(e.get("when", "always"))} for e in r["on"]]
        yield r["id"], full(want), full({"id": n.id, "on": on, "met_by": list(n.met_by)})


KINDS: dict[str, Callable[[Rows, Catalogue, Rows], Iterable[Pair]]] = {"carried": carried, "thresholds": thresholds, "opens": opens, "needs": needs, "town-needs": town_needs}
