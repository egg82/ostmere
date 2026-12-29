"""The needs of the opening (i-0/needs.jsonl) and of the town (needs.jsonl)."""
from ...engine.core.ids import CardId, StoreId
from ..conditions import Case
from ..ids import StateId
from ..opening.needs import Need, NeedFill, NeedSlows, NeedTold, Tone
from ..parts.town_needs import FiresOut, NeedOn, StoreEmpty, TownNeed, WorkedOut
from ..targets import exact
from .source import Json, Source


def needs_of(src: Source) -> tuple[Need, ...]:
    def need(at: str, r: Json) -> Need:
        fill, slows = r["fill"], r["slows"]
        return Need(StoreId(r["need"]), _fill(src, at, fill) if fill else None,
                    NeedSlows(StateId(slows["state"]), src.opened(at, src.when(slows["when"])), exact(slows["hands"])) if slows else None,
                    _told(src, at, r))

    return tuple(n for _, n in src.each("needs", need))


def town_needs_of(src: Source) -> tuple[TownNeed, ...]:
    def need(at: str, r: Json) -> TownNeed:
        for name in r["met_by"]:
            _card(src, name)
        return TownNeed(r["id"], tuple(_on(src, on) for on in r["on"]), tuple(CardId(name) for name in r["met_by"]))

    return tuple(n for _, n in src.each("town-needs", need))


def _on(src: Source, r: Json) -> NeedOn:
    brought: FiresOut | StoreEmpty | WorkedOut
    match [key for key in ("out", "empty", "worked") if key in r]:
        case ["out"]:
            brought = FiresOut(r["out"], tuple(src.rate("", name) for name in r["of"]))
        case ["empty"]:
            src.targets.target("store", r["empty"])
            brought = StoreEmpty(StoreId(r["empty"]))
        case ["worked"]:
            brought = WorkedOut(exact(r["worked"]))
        case _:
            raise ValueError("a need comes on by one of `out`, `empty` and `worked`")
    return NeedOn(brought, exact(r["slows"]), src.when(r.get("when")))


def _card(src: Source, name: str) -> None:
    if all(name != row["id"] for _, row in src.rows["play"]):
        raise ValueError(f"no card {name!r}")


def _told(src: Source, at: str, r: Json) -> NeedTold:
    """The number is the slower hands' or a rate's, whichever the state changes."""
    told, slows = r["told"], r["slows"]
    if (told["rate"] is None) == (slows is None):
        raise ValueError("a need tells of its slower hands or of a rate, and not both")
    by = [slows["hands"]] if slows else [row["amount"] for _, row in src.rows["rates"] if row["id"] == told["rate"]]
    if len(by) != 1:
        raise ValueError(f"{told['rate']} names {len(by)} rates")
    return NeedTold(StateId(told["state"]), src.opened(at, src.when(told["opens"])), Tone(told["tone"]), exact(by[0]))


def _fill(src: Source, at: str, r: Json) -> NeedFill:
    if (r["rate"] is None) == (r["card"] is None):
        raise ValueError("a fill names a rate or a card, and not both")
    if r["card"] is not None:
        _card(src, r["card"])
    return NeedFill(src.rate(at, r["rate"]) if r["rate"] else None, CardId(r["card"]) if r["card"] else None, exact(r["amount"]),
                    tuple(Case(src.when(t["when"]), exact(t["by"])) for t in r["times"]))
