"""carried.jsonl: what a stretch leaves in the save as it ends. Every id must be one the sheets have."""
from collections.abc import Collection, Mapping
from dataclasses import replace

from ...engine.core.ids import StoreId
from ..parts.carried import Carry, Keeps
from ..ids import StateId, StretchId
from ..records import StateDef
from .source import Json, Source, exact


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
        Keeps.STORE: [(row.id, ("store",)), (row.to or "", ("store",))], Keeps.CARD: [(row.id, ("card",))],
        Keeps.SHARE: [(row.id, ("card",)), (row.to or "", ("card",))],
        Keeps.BUILD: [(row.id, ("card",)), *((s, ("store",)) for s in row.back)],
        Keeps.CHOICE: [(row.id, ("state",)), (row.to or "", ("state",))],
        Keeps.OUTLIVES: [(row.id, ("card", "rate", "scene")), *(((row.to, ("card",)),) if row.to else ())],
    }
    left = [(row.leaves, ("state",))] if row.leaves else []
    return tuple(name for name, kinds in (*asked[row.keeps], *left) if all(name not in ids[kind] for kind in kinds))


def carries(src: Source, ids: Mapping[str, Collection[str]]) -> tuple[Carry, ...]:
    out = list[Carry]()
    for name, row in src.each("carried", lambda at, r: carry(src, at, r)):
        lost = unknown(row, ids)
        src.problems += [f"{row.stretch}/{name}: carries what isn't there: {i!r}" for i in lost]
        out += [] if lost else [row]
    return tuple(out)


def in_story(states: Mapping[StateId, StateDef], rows: tuple[Carry, ...]) -> dict[StateId, StateDef]:
    """A state that a choice is carried into is set by the hand-over and kept in the story, so nothing counts it, odd as it is."""
    given = {row.to for row in rows if row.keeps is Keeps.CHOICE}
    return {name: replace(state, measured=False) if name in given else state for name, state in states.items()}
