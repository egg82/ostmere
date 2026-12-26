"""What a rate means that its `acts` has no field for, read from content/reset/sheets/effect-fields.jsonl onto its Effect. A row
names rates by id, or a `for` word that counts walkers."""
from collections.abc import Mapping
from dataclasses import replace

from ..engine.core.ids import CardId
from .compile_effects import Parse
from .effects import CardTarget, Effect, Instead
from .parts.walkers import Floor, Most, Walkers
from .ids import EffectId, StateId
from .targets import Record, Targets, exact, names

FIELDS = frozenset({"walkers_less", "walkers_at_most", "floor_of", "floor_before", "instead", "stages", "change", "leaves"})

type Sheets = Mapping[str, list[tuple[str, Record]]]


def add_fields(effects: dict[EffectId, Effect], sheets: Sheets, targets: Targets, parse: Parse) -> list[str]:
    """Changes `effects` in place. Returns a problem for each row that says something nothing can take."""
    rows = [r for _, r in sheets.get("effect-fields", [])]
    problems = [f"effect-fields: unknown field in {sorted(r)}" for r in rows if not r.keys() <= FIELDS | {"word", "rates", "why"}]
    words = {str(r["word"]): int(r["walkers_less"]) for r in rows if "word" in r}
    for at, word in _for_words(sheets):
        if word in words and at in effects:
            effects[at] = replace(effects[at], walkers=Walkers(words[word]))
    for row in rows:
        for name in names(row, "rates"):
            at = EffectId(name)
            try:
                effects[at] = _added(effects[at], row, effects, targets, parse)
            except (ValueError, KeyError) as fault:
                problems.append(f"effect-fields: {name}: {fault!r}")
    return problems


def _for_words(sheets: Sheets) -> list[tuple[EffectId, str]]:
    found = [(f"{s}/{r['id']}", r) for s, r in sheets.get("rates", [])]
    for s, r in sheets.get("play", []):
        pays: list[Record] = r.get("pays") or []
        found += [(f"{s}/{r['id']}/pays/{n}", p) for n, p in enumerate(pays)]
    return [(EffectId(at), str(r["acts"]["for"])) for at, r in found if "for" in r.get("acts", {})]


def _added(effect: Effect, row: Record, effects: Mapping[EffectId, Effect], targets: Targets, parse: Parse) -> Effect:
    if "walkers_less" in row or "walkers_at_most" in row:
        effect = replace(effect, walkers=_walkers(effect, row, targets))
    if "floor_of" in row:
        of, before = (tuple(EffectId(i) for i in names(row, k)) for k in ("floor_of", "floor_before"))
        if gone := [i for i in (*of, *before) if i not in effects]:
            raise ValueError(f"names rates that aren't there: {gone}")
        effect = replace(effect, floor=Floor(of, before))
    if "instead" in row:
        other = targets.target("person", str(row["instead"]["person"]))
        effect = replace(effect, instead=Instead(parse(str(row["instead"]["when"])), (other,)))
    if "stages" in row:
        effect = replace(effect, stages=tuple(int(exact(n)) for n in row["stages"]))
    if "change" in row:
        targets.target("state", str(row["change"]))
        effect = replace(effect, change=StateId(str(row["change"])))
    if "leaves" in row:
        effect = replace(effect, leaves=exact(row["leaves"]))
    return effect


def _walkers(effect: Effect, row: Record, targets: Targets) -> Walkers:
    if effect.walkers is None:
        raise ValueError("counts no walkers")
    most = row.get("walkers_at_most")
    if most is None:
        return replace(effect.walkers, less=effect.walkers.less + int(row.get("walkers_less", 0)))
    card = CardId(str(most["card"]))
    targets.target("card", card)
    targets.target("state", str(most["less"]))
    if CardTarget(card) not in effect.each:
        raise ValueError(f"doesn't count {card}")
    return replace(effect.walkers, most=Most(card, int(exact(most["of"])), StateId(str(most["less"]))))
