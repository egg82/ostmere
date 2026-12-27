"""carried.jsonl: what a stretch leaves in the save as it ends. Every id must be one the sheets have."""
from collections.abc import Collection, Mapping

from ...engine.core.ids import StoreId
from ..parts.carried import Carry, Keeps
from ..ids import StateId, StretchId
from .source import Json, Row, Source, exact


def carry(src: Source, at: str, r: Json) -> Carry:
    until = r.get("until")
    return Carry(StretchId(at), Keeps(r["keeps"]), r["id"], r.get("to"), exact(r["amount"]) if "amount" in r else None,
                 tuple(StoreId(s) for s in r.get("back", ())), StateId(r["leaves"]) if "leaves" in r else None,
                 None if until is None else src.when(until),
                 tuple(r.get("values", {}).items()), r.get("stands", False))


def unknown(row: Carry, ids: Mapping[str, Collection[str]]) -> tuple[str, ...]:
    """The ids in it that are nowhere. `ids` is those of each kind: state, store, card, rate, and scene: a scene record of a stretch that carries things."""
    asked: dict[Keeps, list[tuple[str, tuple[str, ...]]]] = {
        Keeps.STATE: [(row.id, ("state",))], Keeps.COUNT: [(row.id, ("state", "store"))],
        Keeps.STORE: [(row.id, ("store",)), (row.to or "", ("store",))], Keeps.CARD: [(row.id, ("card",)), *(((row.to, ("card",)),) if row.to else ())],
        Keeps.SHARE: [(row.id, ("card",)), (row.to or "", ("card",))],
        Keeps.BUILD: [(row.id, ("card",)), *((s, ("store",)) for s in row.back)],
        Keeps.CHOICE: [(row.id, ("state",)), (row.to or "", ("state",))],
        Keeps.OUTLIVES: [(row.id, ("card", "rate", "scene")), *(((row.to, ("card",)),) if row.to else ())],
    }
    left = [(row.leaves, ("state",))] if row.leaves else []
    return tuple(name for name, kinds in (*asked[row.keeps], *left) if all(name not in ids[kind] for kind in kinds))


def renamed(rows: dict[str, list[Row]]) -> dict[str, list[Row]]:
    """An opening card and a later stretch's standing card may have one id, where the opening's `share` row names another: the later
    record, its lines and what meets a need in town then go by that name."""
    opening = {(at, r["id"]): r["to"] for at, r in rows.get("carried", ()) if r["keeps"] == Keeps.SHARE.value}
    taken = {card: to for (at, card), to in opening.items() if any(r["id"] == card and s != at for s, r in rows["play"])}
    stretches = {at for at, card in opening if card in taken}

    def new(at: str, r: Json) -> Json:
        return r if at in stretches else {**r, "id": taken.get(r["id"], r["id"])}

    lines = {f"card:{card}": f"card:{to}" for card, to in taken.items()}
    return {
        **rows,
        "play": [(at, new(at, r)) for at, r in rows["play"]],
        "lines": [(at, r if at in stretches else {**r, "in": lines.get(r["in"], r["in"])}) for at, r in rows["lines"]],
        "town-needs": [(at, {**r, "met_by": [taken.get(c, c) for c in r["met_by"]]}) for at, r in rows.get("town-needs", ())],
    }


def carries(src: Source, ids: Mapping[str, Collection[str]]) -> tuple[Carry, ...]:
    out = list[Carry]()
    for name, row in src.each("carried", lambda at, r: carry(src, at, r)):
        lost = unknown(row, ids)
        src.problems += [f"{row.stretch}/{name}: carries what isn't there: {i!r}" for i in lost]
        out += [] if lost else [row]
    return tuple(out)
