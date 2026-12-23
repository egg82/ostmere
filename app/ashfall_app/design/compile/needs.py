"""The needs of the opening (needs.jsonl)."""
from ...engine.core.ids import CardId, StoreId
from ..conditions import Case
from ..ids import EffectId, StateId
from ..opening.needs import Need, NeedFill, NeedSlows
from ..targets import exact
from .source import Json, Source


def needs_of(src: Source) -> tuple[Need, ...]:
    def need(_: str, r: Json) -> Need:
        fill, slows = r["fill"], r["slows"]
        return Need(StoreId(r["need"]), _fill(src, fill) if fill else None,
                    NeedSlows(StateId(slows["state"]), src.when(slows["when"]), exact(slows["hands"])) if slows else None)

    return tuple(n for _, n in src.each("needs", need))


def _fill(src: Source, r: Json) -> NeedFill:
    rates, cards = ({row["id"] for _, row in src.rows[file]} for file in ("rates", "play"))
    if (r["rate"] is None) == (r["card"] is None):
        raise ValueError("a fill names a rate or a card, and not both")
    if r["rate"] not in rates | {None} or r["card"] not in cards | {None}:
        raise ValueError(f"no rate or card {r['rate'] or r['card']!r}")
    return NeedFill(EffectId(r["rate"]) if r["rate"] else None, CardId(r["card"]) if r["card"] else None, exact(r["amount"]),
                    tuple(Case(src.when(t["when"]), exact(t["by"])) for t in r["times"]))
