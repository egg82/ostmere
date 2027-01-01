"""The whole compile, in the order the kinds need each other."""
import hashlib
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, replace
from functools import cache

from ...engine.core.ids import CardId, StoreId
from ..catalogue import Catalogue, CatalogueError, Sum
from ..compile_effects import cards as cards_of
from ..conditions import Cases, Fact
from ..effect_sheets import Sheets, by_kind, effects_of, known, narrowed
from ..effects import CardTarget, Effect, Meant, SceneTarget, Target
from ..ids import BUILT, BeatId, EffectId, SumId
from ..sum_index import Bad, Index
from ..sum_language import parse as parse_sum
from ..targets import Targets, read_rows
from . import checks, story
from .cards import Cards, abilities_of
from .carried import carries
from .census import census
from .checks_names import atoms, conditions
from .given import given
from .heaps import heaps_of
from .levels import levels_of
from .maps import maps_of
from .needs import needs_of, town_needs_of
from .opens import opens_of
from .page import Pages, sum_of
from .placed import presses_of
from .released import may_join, read_released
from .source import Json, Source, read


@dataclass(frozen=True)
class _Sheet:
    id: str
    records: Mapping[str, list[Json]]

    def __getitem__(self, kind: str, /) -> list[Json]:
        return self.records[kind]


def digest(files: Mapping[str, str]) -> str:
    whole = hashlib.sha256()
    for path in sorted(files):
        whole.update(f"{path}\0{len(files[path])}\0{files[path]}".encode())
    return whole.hexdigest()


def _bare(targets: tuple[Target, ...]) -> tuple[Target, ...]:
    """The table names a card or a scene as `<stretch>/<id>`. No two share an id, so everything else has it bare."""
    return tuple(replace(t, card=_card(t.card)) if isinstance(t, CardTarget) and "/" in t.card
                 else replace(t, beat=BeatId(t.beat.rpartition("/")[2])) if isinstance(t, SceneTarget) and "/" in t.beat else t
                 for t in targets) if targets else targets


def _card(name: str) -> CardId:
    return CardId(name.rpartition("/")[2])


def _bared(e: Effect) -> Effect:
    walkers = e.walkers
    if walkers and walkers.most and "/" in walkers.most.card:
        walkers = replace(walkers, most=replace(walkers.most, card=_card(walkers.most.card)))
    reaches, within, each = _bare(e.reaches), _bare(e.within), _bare(e.each)
    if reaches == e.reaches and within == e.within and each == e.each and walkers is e.walkers:
        return e
    return replace(e, reaches=reaches, within=within, each=each, walkers=walkers)


def _effects(src: Source, sheets: Sheets) -> dict[EffectId, Effect]:
    """Rates, pays and costs. What a scene or an answer gives is a Move, so no gift is here to be given twice."""
    made = effects_of(sheets, src.when)
    src.problems += made.problems + narrowed(sheets, src.when, made.effects)
    rates = {f"{at}/{r['id']}": at for at, r in src.rows["rates"]}
    out: dict[EffectId, Effect] = {}
    for name, e in made.effects.items():
        if name.rsplit("/", 2)[-2] in ("gives", "takes"):
            continue
        out[name] = replace(_bared(e), when=src.opened(rates[name], e.when, name=name.rpartition("/")[2]) if name in rates else e.when)
        assert len(cards_of(out[name])) == len(cards_of(e))
    return out


class _Sums:
    def __init__(self, src: Source) -> None:
        self.src, self.made = src, dict[SumId, Sum]()
        rows = src.rows
        sheets = [_Sheet(at, {k: [r for s, r in rows[k] if s == at] for k in ("rates", "play", "offers", "beats", "states")})
                  for at in src.stretches]
        self.index = Index(sheets, [r for _, r in rows["ui-words"]], [r["name"] for _, r in rows["sum-names"]],
                           {r["person"] for _, r in rows["people"]})

    def add(self, text: str) -> SumId:
        """One sum for each text, whichever blanks share it."""
        name = SumId(text)
        if name not in self.made:
            self.made[name] = Sum(name, parse_sum(text, self.index))
        return name

    def rows(self) -> dict[tuple[str, str], tuple[Cases[SumId], str]]:
        out: dict[tuple[str, str], tuple[Cases[SumId], str]] = {}
        for _, r in self.src.rows["sums"]:
            try:
                out[r["stretch"], r["from"]] = self.src.cases(r["source"], "source", self.add), r.get("as", "")
            except Bad as fault:
                self.src.problems.append(f"{r['stretch']}/sums: {fault}")
        return out


def _own(src: Source, sums: _Sums) -> dict[str, SumId]:
    """Fills that are their own sum: a count or a choice by name, `stage:`, `input:`, `cost:`; `built` is the list of what ended."""
    out: dict[str, SumId] = {}
    fills = {f for kind in ("lines", "ui-words")
             for _, r in src.rows[kind] for f in r.get("fills", {}).values() if isinstance(f, str)}
    for fill in sorted(fills):
        try:
            out[fill] = BUILT if fill == "built" else sums.add(sum_of(src, fill))
        except Bad as fault:
            src.problems.append(f"fill {fill}: {fault}")
    return out


def _unique(src: Source, kind: str) -> Iterator[str]:
    seen = set[str]()
    for at, r in src.rows[kind]:
        if r["id"] in seen:
            yield f"{at}/{r['id']}: a second {kind} record with this id"
        seen.add(r["id"])


def compile_sheets(files: Mapping[str, str], released: str = "") -> Catalogue:
    """The sheets, as path under content/reset/sheets to text, and the text of content/reset/released.jsonl. Raises
    CatalogueError with every fault found. The checks run once every record compiles: one that is missing would trip them."""
    made, problems = compile_found(files)
    if not problems:
        held = read_released(released)
        problems = checks.problems(made, held, may_join(read(files), made.stretches) if held else frozenset())
    if problems:
        raise CatalogueError(problems)
    return made


def compile_found(files: Mapping[str, str]) -> tuple[Catalogue, tuple[str, ...]]:
    """What did compile, and every fault. A record with a fault is left out, so only a test may use a catalogue that has any.
    The order the files come in makes no difference: records keep the order of their paths."""
    files = {path: files[path] for path in sorted(files, key=lambda path: path.split("/"))}
    decode = cache(read_rows)  # both readers hold the same records, and neither changes one
    rows = read(files, decode)
    sheets = by_kind(files, decode)
    src = Source(rows, Targets((r for _, r in rows["targets"]), known(sheets)))
    src.problems += census(rows)
    for kind in ("states", "beats", "offers", "play", "lines", "town-needs"):
        src.problems += _unique(src, kind)
    effects = _effects(src, sheets)
    sums, pages, cards = _Sums(src), Pages(src), Cards(src, effects)
    rowed = sums.rows()
    asked, texts = story.Questions(src, effects), story.Lines(src, rowed, _own(src, sums))
    lines = [line for _, line in src.each("lines", texts.line)]
    order = src.stretches
    crews = [(order[at].order, crew) for at, r in rows["crews"] for _, crew in [("", cards.crew(at, r))]]
    levels = levels_of(src)
    states = {s.id: s for _, s in src.each("states", lambda at, r: story.state(src, at, r, levels))}
    beats = {b.id: b for _, b in src.each("beats", lambda at, r: story.beat(src, at, r))}
    questions = {q.id: q for _, q in src.each("offers", asked.question)}
    apart = {t.card: e.id for e in effects.values() if e.meant is Meant.BETWEEN for t in e.reaches if isinstance(t, CardTarget)}
    kept = {c.id: replace(c, between=apart.get(c.id)) for _, c in src.each("play", cards.card)}
    made = Catalogue(
        digest(files), tuple(order.values()), states | given(), beats, questions,
        kept,
        tuple(crew for _, crew in sorted(crews, key=lambda c: -c[0])), pages.roster(), effects,
        tuple(b for _, b in src.each("bill", cards.bill)), story.by_place(src, lines), frozenset(line.id for line in lines),
        frozenset(StoreId(i) for i in src.targets.known.ids["store"]), sums.made, pages.all(), needs_of(src), opens_of(src),
        town_needs=town_needs_of(src))
    ids = {"state": made.states, "store": made.stores, "card": made.cards, "rate": {r["id"] for _, r in rows["rates"]},
           "scene": {r["id"] for at, r in rows["scene"] if at in src.over}}
    made = replace(made, carried=carries(src, ids), heaps=heaps_of(made.states, made.cards, made.effects), maps=maps_of(src),
                   presses=presses_of(src, made.cards.values()),
                   abilities=abilities_of(src, made.people, made.cards.values(), effects.values()))
    asked = {id(when): when for when, _ in conditions(made)}.values()
    made = replace(made, awaited=frozenset(CardId(a.name) for when in asked for a in atoms(when) if a.fact is Fact.BEGUN))
    return made, tuple(src.problems)
