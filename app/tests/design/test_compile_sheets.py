"""The compile step over the real sheets, against the sheet tools' own reader, and red on planted faults."""
import json
from functools import cache

import sheet_model
from design_sheets import SHEETS

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.build import compile_found, compile_sheets
from ashfall_app.design.compile.census import census
from ashfall_app.design.compile.source import read
from ashfall_app.design.effects import CardTarget, SceneTarget
from ashfall_app.design.records import Slot


@cache
def files() -> dict[str, str]:
    return {str(p.relative_to(SHEETS)): p.read_text(encoding="utf-8") for p in SHEETS.rglob("*.json*")}


@cache
def compiled() -> Catalogue:
    return compile_sheets(files())


def test_counts_and_texts_are_the_sheets() -> None:
    made = compiled()
    sheets = sheet_model.load(SHEETS)
    raw = {kind: [r["id"] for s in sheets for r in s[kind]] for kind in ("states", "beats", "offers", "play")}
    got = {"states": made.states, "beats": made.beats, "offers": made.questions, "play": made.cards}
    counts = {kind: len(ids) for kind, ids in got.items()} | {"lines": len(made.line_ids), "sums": len(made.sums)}
    print(counts)
    for kind, ids in raw.items():
        assert ids and list(got[kind]) == ids, kind
    texts = {r["id"]: (r["text"], float(r["seq"]), r["in"]) for s in sheets for r in s["lines"]}
    assert {line.id: (line.text, float(line.seq), line.where.value if isinstance(line.where, Slot) else line.where)
            for group in made.lines.values() for line in group} == texts


def test_a_new_field_is_on_neither_list() -> None:
    rows = read(files())
    assert not list(census(rows))
    for kind in rows:
        at, first = rows[kind][0]
        assert list(census({kind: [(at, first | {"unheard_of": 1})]})), kind


def test_a_second_record_with_an_id_is_a_fault() -> None:
    path = "i-1/states.jsonl"
    first = files()[path].splitlines()[0]
    name = json.loads(first)["id"]
    assert any(p.startswith(f"i-1/{name}: a second states") for p in compile_found(files() | {path: files()[path] + "\n" + first})[1])


def test_every_card_and_scene_an_effect_names_is_a_record() -> None:
    made = compiled()
    cards, scenes = set[str](), set[str]()
    for e in made.effects.values():
        targets = (*e.reaches, *e.within, *e.each, *(e.instead.reaches if e.instead else ()))
        cards |= {t.card for t in targets if isinstance(t, CardTarget)}
        cards |= {e.walkers.most.card} if e.walkers and e.walkers.most else set()
        scenes |= {t.beat for t in targets if isinstance(t, SceneTarget)}
    assert cards and cards <= made.cards.keys()
    assert scenes and scenes <= made.beats.keys()
