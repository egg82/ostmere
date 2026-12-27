"""Check what only the opening may have: files that no other stretch has, and fields of its own in the files they share.

What each means is what app/ashfall_app/design/compile reads it as."""
from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

from sheet_check import Names
from sheet_model import FILES, LENT, OPENING, OWN, Record, Sheet, renamed, value_cases

FIELDS = {
    "opens": "id kind when source",
    "thresholds": "state measures of set level ends source",
    "needs": "need source fill fill.rate fill.card fill.amount fill.times fill.times.when fill.times.by slows slows.state slows.when slows.hands "
             "told told.state told.opens told.tone told.rate",
    "carried": "keeps id to amount back leaves until values stands",
}
HEAD = ("second_day", "light")
"""The fields that stretch.json has for the opening alone."""
LIGHTS = ("dark", "cold", "night", "morning", "day", "dusk")
PARTS = ("book", "mix", "ring", "ledger", "craft")
"""The parts of the page that open bit by bit, each with a `screen` record."""
MEASURES = {"store": "store", "skill": "skill", "practice": "skill", "need": None, "running": "card", "rules": "crew"}
"""What a level can be of, and the kind of name that is."""
TONES = ("cold", "hungry", "tired")
KEEPS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "state": (("state",), ()), "count": (("state", "store"), ()), "store": (("store",), ("store",)), "card": (("card",), ()),
    "share": (("card",), ("card",)), "build": (("card",), ()), "choice": (("state",), ("state",)), "outlives": (("card", "rate", "scene"), ("card",)),
}
"""What a carried `id` names, and what its `to` does."""
NOT_WITH_PASSES = ("who", "crew", "hours_out", "at_share", "kind", "lands", "at_once")

type Ids = dict[str, set[str]]


def problems(sheets: list[Sheet], ui: list[Record], targets: list[Record], root: Path) -> list[str]:
    names = Names()
    for sheet in sheets:
        names.add(sheet)
    ids: Ids = {"state": names.by["state"], "crew": {r["crew"] for s in sheets for r in s["crews"]}, "card": names.by["stage"], "rate": {r["id"] for s in sheets for r in s["rates"]},
                "scene": {r["id"] for s in sheets if s.id == OPENING for r in s["scene"]},
                "skill": {w["id"] for w in ui if w["kind"] == "skill"},
                "store": {w["id"] for w in ui if w["kind"] == "item"} | {i for t in targets if t["kind"] == "store" for i in t["ids"]}}
    ids["card"] = ids["card"] | set(renamed(sheets).values())
    out = list[str]()
    for sheet in sheets:
        found = _opening(sheet, names, ids, root) if sheet.id == OPENING else _elsewhere(sheet, root)
        out += [f"{sheet.id}: {x}" for x in found]
    return out


def _elsewhere(sheet: Sheet, root: Path) -> Iterator[str]:
    there = {p.name for p in (root / sheet.id).glob("*.jsonl")}
    yield from (f"{kind}.jsonl is for the opening alone" for kind in (*OWN, *LENT) if f"{kind}.jsonl" in there)
    yield from (f"`{field}` is for the opening alone" for field in HEAD if field in sheet.head)
    for kind, field in (("play", "passes"), ("play", "glows"), ("rates", "same_pace")):
        yield from (f"{kind} {r['id']}: `{field}` is for the opening alone" for r in sheet[kind] if field in r)


def _opening(sheet: Sheet, names: Names, ids: Ids, root: Path) -> Iterator[str]:
    known = {f"{k}.jsonl" for k in (*FILES, *OWN, *LENT)}
    yield from (f"no such kind of file: {p.name}" for p in sorted((root / sheet.id).glob("*.jsonl")) if p.name not in known)
    yield from (f"second_day: {w}" for w in names.wrong(sheet.head.get("second_day", "always")))
    yield from (f"light: {w}" for w in _light(sheet.head.get("light", []), names))
    yield from (f"beat {b['id']} lands now, so it can't be at_once or repeat" for b in sheet["beats"] if b["lands"] == "now" and (b.get("at_once") or b.get("repeats")))
    for card in sheet["play"]:
        yield from (f"card {card['id']}: {w}" for w in _passes(card))
        if card.get("glows", True) is not True:
            yield f"card {card['id']}: `glows` can only be true"
    for rate in sheet["rates"]:
        yield from (f"rate {rate['id']}: {w}" for w in _rate(rate, ids))
    for kind, name, check in (("opens", "id", _opens), ("thresholds", "state", _level), ("needs", "need", _need), ("carried", "id", _carried)):
        for record in sheet[kind]:
            where = f"{kind} {record.get(name)}"
            unknown = [p for p in dict.fromkeys(_paths(record)) if p not in FIELDS[kind].split() and not p.startswith("values.")]
            yield from (f"{where}: no field {p}" for p in unknown)
            try:
                yield from (f"{where}: {w}" for w in check(record, sheet, names, ids))
            except KeyError as missing:
                yield f"{where}: it has no {missing.args[0]}"
    levels = [r.get("state") for r in sheet["thresholds"]]
    yield from (f"thresholds {s}: a second level for this state" for s in dict.fromkeys(levels) if levels.count(s) > 1)
    yield from (f"screen: nothing opens {p}" for p in PARTS if p not in {s["id"] for s in sheet["screen"]})


def _light(told: list[Record], names: Names) -> Iterator[str]:
    """Read first match first, so the last always holds."""
    yield from (w for case in told for w in names.wrong(case["when"]))
    yield from (f"no light {case['light']!r}" for case in told if case["light"] not in LIGHTS)
    if not told or told[-1]["when"] != "always":
        yield "the last case isn't `always`"


def _paths(value: Record | list[Any] | str | float | None, at: str = "") -> Iterator[str]:
    """Every field in a record, with the ones it is in."""
    if isinstance(value, list):
        for inner in value:
            yield from _paths(inner, at)
    elif isinstance(value, dict):
        for key, held in value.items():
            yield f"{at}{key}"
            yield from _paths(held, f"{at}{key}.")


def _passes(card: Record) -> Iterator[str]:
    """A card with `passes` has nobody on it: its time goes by itself."""
    if card.get("passes", True) is not True:
        yield "`passes` can only be true"
    if "passes" not in card:
        if "who" not in card:
            yield "nobody does it"
        return
    if named := [k for k in NOT_WITH_PASSES if card.get(k)]:
        yield f"it passes by itself, and has {named}"
    if any("own_days" in c["inputs"] for c in _cases(card["inputs"], "inputs")):
        yield "it passes by itself, and takes days of the player's own"
    if not all(c["work_hh"] > 0 for c in _cases(card["work_hh"], "work_hh")):
        yield "it passes by itself, in no time"


def _cases(value: Any, key: str) -> list[Record]:
    return value_cases({"values": value}) if isinstance(value, list) else [{"when": "always", key: value}]


def _rate(rate: Record, ids: Ids) -> Iterator[str]:
    acts: Record = rate["acts"]
    if "same_pace" in rate and (rate["same_pace"] is not True or acts["on"] != "top"):
        yield "only a level has the same pace, and it can only be true"
    if acts.get("per") == "hand_hour" and not (acts["on"] == "store" and acts["op"] == "add" and acts.get("for") in ids["card"]):
        yield "what comes by the `hand_hour` goes into a store, and `for` names its one card"


def _opens(r: Record, _: Sheet, names: Names, ids: Ids) -> Iterator[str]:
    if r["kind"] not in ("store", "skill"):
        yield f"no kind {r['kind']!r}"
    elif r["id"] not in ids[r["kind"]]:
        yield f"no {r['kind']} {r['id']!r}"
    yield from names.wrong(r["when"])


def _level(r: Record, sheet: Sheet, _: Names, ids: Ids) -> Iterator[str]:
    state = next((s for s in sheet["states"] if s["id"] == r["state"]), Record())
    if not state.get("odd") or state["kind"] != "flag":
        yield "a level sets a flag that is `odd`"
    if r["measures"] not in MEASURES:
        yield f"nothing measures {r['measures']!r}"
    elif (kind := MEASURES[r["measures"]]) and r["of"] not in ids[kind]:
        yield f"no {kind} {r['of']!r}"
    if r["set"] not in ("at_most", "at_least"):
        yield f"it can't be set {r['set']!r}"
    elif r["ends"] is not None and (r["ends"] < r["level"] if r["set"] == "at_most" else r["ends"] > r["level"]):
        yield "it would end where it is set"


def _need(r: Record, sheet: Sheet, names: Names, ids: Ids) -> Iterator[str]:
    fill, slows, told = r["fill"], r["slows"], r["told"]
    if fill:
        if (fill["rate"] is None) == (fill["card"] is None):
            yield "a fill names a rate or a card, and not both"
        yield from (f"no {k} {fill[k]!r}" for k, own in (("rate", "rates"), ("card", "play")) if fill[k] is not None and fill[k] not in {x["id"] for x in sheet[own]})
        yield from (w for t in fill["times"] for w in names.wrong(t["when"]))
    if (told["rate"] is None) == (slows is None):
        yield "a need tells of its slower hands or of a rate, and not both"
    if told["rate"] is not None and told["rate"] not in {x["id"] for x in sheet["rates"]}:
        yield f"no rate {told['rate']!r}"
    if told["tone"] not in TONES:
        yield f"no tone {told['tone']!r}"
    for part, when in ((slows, "when"), (told, "opens")):
        if part:
            yield from names.wrong(part[when])
            if part["state"] not in ids["state"]:
                yield f"no state {part['state']!r}"


def _carried(r: Record, _: Sheet, names: Names, ids: Ids) -> Iterator[str]:
    if r["keeps"] not in KEEPS:
        yield f"it can't be kept as {r['keeps']!r}"
        return
    kinds, to = KEEPS[r["keeps"]]
    asked: list[tuple[str, tuple[str, ...]]] = [(r["id"], kinds), *((s, ("store",)) for s in r.get("back", []))]
    asked += [(r["leaves"], ("state",))] if "leaves" in r else []
    asked += [(r.get("to", ""), to)] if to and ("to" in r or r["keeps"] != "outlives") else []
    yield from (f"carries what isn't there: {name!r}" for name, kinds in asked if all(name not in ids[k] for k in kinds))
    yield from names.wrong(r.get("until", "always"))
