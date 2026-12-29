"""Every effect of the sheets in one pass, and the checks that need them all: EN3, EN4, EN5, EN93, EN95, EN127."""
import re
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any

from ..engine.core.ids import CardId
from .compile_effects import EffectCompiler, Parse, cards, reaches_store
from .effect_fields import add_fields
from .effects import CardTarget, Effect, On
from .ids import EffectId
from .targets import Known, Record, Targets, read_rows

NAME = re.compile(r"(?:vocabulary/|(?P<stretch>[^/]+)/)?(?P<kind>[a-z-]+?)(?:-\d+)?\.jsonl$")


@dataclass
class EffectSheets:
    effects: dict[EffectId, Effect] = field(default_factory=dict[EffectId, Effect])
    said: int = 0
    moves: list[str] = field(default_factory=list[str])
    """The gifts that move a part of a store. They are no effect: records.Move is made of them."""
    problems: list[str] = field(default_factory=list[str])


NARROWED = frozenset({"i-6/r_ash_beds_crop", "ii-6/r_bend_found", "iv-5/r_birth_odds_both", "iv-5/r_birth_odds_one",
                      "iv-6/r_ash_lamps", "iii-5/r_greens_frost", "iii-5/r_fed_beds_low", "iii-6/r_small_low"})
"""The rates that a phrase of the targets still gives a condition their own `when` doesn't say (ruling 1092). It only shrinks."""
type Sheets = Mapping[str, list[tuple[str, Record]]]


def kind_of(kind: str, stretch: str) -> str:
    """The needs.jsonl beside the stretches' folders is the town's, and has none of the opening's fields."""
    return "town-needs" if kind == "needs" and not stretch else kind


def by_kind(files: Mapping[str, str]) -> Sheets:
    """Records by kind of file, each with its stretch, or "" for a file that serves them all."""
    found: dict[str, list[tuple[str, Record]]] = {}
    for path, text in files.items():
        if hit := NAME.fullmatch(path):
            at = hit["stretch"] or ""
            found.setdefault(kind_of(hit["kind"], at), []).extend((at, r) for r in read_rows(text))
    return found


def known(sheets: Sheets) -> Known:
    def ids(kind: str, key: str = "id") -> frozenset[str]:
        return frozenset(str(r[key]) for _, r in sheets.get(kind, []))

    words = sheets.get("ui-words", [])
    play = [(f"{s}/{r['id']}", r) for s, r in sheets.get("play", [])]
    return Known({"store": frozenset(str(r["id"]) for _, r in words if r["kind"] == "item") | ids("needs", "need"),
                  "skill": frozenset(str(r["id"]) for _, r in words if r["kind"] == "skill"),
                  "card": frozenset(i for i, _ in play), "person": ids("people", "person"),
                  "crew": ids("crews", "crew"), "place": ids("pages", "place"), "state": ids("states"),
                  "scene": frozenset(f"{s}/{r['id']}" for s, r in sheets.get("beats", [])), "bill": ids("bill"),
                  "consumer": frozenset(i for i, _ in play), "event": frozenset(), "measured": frozenset()},
                 tuple(i for i, r in play if r.get("crosses")),
                 {i: str(r["street"]) for i, r in play if r.get("street")})


def compile_effects(files: Mapping[str, str], parse: Parse) -> EffectSheets:
    return effects_of(by_kind(files), parse)


def _maker(sheets: Sheets, parse: Parse) -> EffectCompiler:
    stretches: dict[str, tuple[str, ...]] = {}
    for stretch, r in sheets.get("rates", []):
        stretches[str(r["id"])] = (*stretches.get(str(r["id"]), ()), stretch)
    return EffectCompiler(Targets((r for _, r in sheets.get("targets", [])), known(sheets)), parse, stretches)


def narrowed(sheets: Sheets, parse: Parse, made: Mapping[EffectId, Effect]) -> list[str]:
    """A rate's `when` alone says when it holds: a phrase says whom or what it reaches. Needs the conditions' own parser."""
    maker, found = _maker(sheets, parse), list[str]()
    for stretch, record in sheets.get("rates", []):
        at = EffectId(f"{stretch}/{record['id']}")
        if at not in made:
            continue
        word = maker.narrowed(at, record)
        if word is not None and at not in NARROWED:
            found.append(f"{at}: the phrase {word!r} adds a condition that its `when` doesn't say")
        elif word is None and at in NARROWED:
            found.append(f"{at}: no phrase adds a condition to it any more: take it out of NARROWED")
    return found


def effects_of(sheets: Sheets, parse: Parse) -> EffectSheets:
    """Every rate, `pays`, cost and gift, or a problem that names the record."""
    maker = _maker(sheets, parse)
    out = EffectSheets()
    for name, make in _jobs(sheets, maker, out.moves):
        try:
            made = make()
        except (ValueError, KeyError, AssertionError) as fault:
            out.problems.append(f"{name}: {fault}")
            continue
        if made is None:
            out.said += 1
        else:
            out.effects[made.id] = made
    out.problems += add_fields(out.effects, sheets, maker.targets)
    out.problems += [*circles(out.effects), *missing_skips(out.effects)]
    return out


type Job = tuple[str, Callable[[], Effect | None]]


def _jobs(sheets: Sheets, maker: EffectCompiler, moves: list[str]) -> Iterator[Job]:
    for s, r in sheets.get("rates", []):
        yield f"{s}/{r['id']}", lambda s=s, r=r: maker.rate(s, r)
    for s, r in sheets.get("play", []):
        for n, p in enumerate(_list(r.get("pays"))):
            yield f"{s}/{r['id']}/pays/{n}", lambda c=f"{s}/{r['id']}", n=n, p=p: maker.pays(c, n, p)
    for _, r in sheets.get("offers", []):
        for part in _answers(r):
            at = f"{r['id']}/{part.get('id', 'left')}"
            for n, (word, amount, when) in enumerate(_costs(part.get("cost"))):
                yield f"{at}/cost/{n}", lambda at=at, n=n, w=word, a=amount, c=when: maker.cost(at, n, w, a, c)
            yield from _gifts(at, part, maker, moves)
    for s, r in sheets.get("beats", []):
        yield from _gifts(f"{s}/{r['id']}", r, maker, moves)


def _gifts(at: str, record: Record, maker: EffectCompiler, moves: list[str]) -> Iterator[Job]:
    for key in ("gives", "takes"):
        for n, g in enumerate(_list(record.get(key))):
            if g["amount"] in ("all", "half"):
                moves.append(f"{at}/{key}/{n}")
            else:
                yield f"{at}/{key}/{n}", lambda g=g, n=n, t=key == "takes": maker.gift(at, n, g, t)


def _answers(offer: Record) -> Iterator[Record]:
    change: Record = offer.get("change") or {}
    yield from _list(offer.get("answers"))
    yield from (c | {"id": f"change/{c['id']}"} for c in _list(change.get("answers")))
    left = offer.get("left")
    if left:
        yield from _list([left])


def _costs(cost: Any) -> Iterator[tuple[str, object, str]]:
    cases: list[dict[str, Any]] = _list(cost) if isinstance(cost, list) else [{"when": "always", "cost": cost or {}}]
    for case in cases:
        for word, amount in case["cost"].items():
            yield word, amount, case["when"]


def _list(value: Any) -> list[dict[str, Any]]:
    """The records of a list; a field that is words or missing has none."""
    return [v for v in value or () if isinstance(v, dict)]


def circles(effects: Mapping[EffectId, Effect]) -> list[str]:
    """EN5: following takes_over never comes back to where it began."""
    found: list[str] = []
    for start in effects:
        todo, seen = list(effects[start].takes_over), set[EffectId]()
        while todo:
            at = todo.pop()
            if at == start:
                found.append(f"{start}: takes_over goes round in a circle")
                break
            if at not in seen and at in effects:
                seen.add(at)
                todo += effects[at].takes_over
    return found


def missing_skips(effects: Mapping[EffectId, Effect]) -> list[str]:
    return [f"{e.id}: leaves alone a rate that isn't there: {i}" for e in effects.values() for i in e.skips if i not in effects]


def acts_on_cards(effect: Effect) -> tuple[str, ...]:
    """EN93, EN95: the cards one effect reaches or counts."""
    return tuple(dict.fromkeys(cards(effect)))


def multiplied(effects: Mapping[EffectId, Effect], by: EffectId, store: str) -> tuple[EffectId, ...]:
    """EN127: the needs for a store that a multiplying rate acts on."""
    rate = effects[by]
    if rate.cuts:
        return rate.cuts
    return tuple(e.id for e in effects.values() if e.on in (On.NEED, On.LESSER_NEED) and e.id != by
                 and e.id not in rate.skips and reaches_store(e, store))


def unpaired(effects: Mapping[EffectId, Effect], pairs: Mapping[str, tuple[str, ...]]) -> list[str]:
    """EN95: an effect on a case that misses a card which unpicks it."""
    return [f"{e.id}: reaches {case} and not {also}" for e in effects.values() for case, others in pairs.items()
            for also in others if CardTarget(CardId(case)) in e.reaches and CardTarget(CardId(also)) not in e.reaches]
