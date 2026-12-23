"""The compile step over the real sheets, against the sheet tools' own reader, and red on planted faults."""
import json
import re
from functools import cache

import sheet_model
from design_sheets import SHEETS

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.build import compile_found
from ashfall_app.design.compile.census import census
from ashfall_app.design.compile.source import read
from ashfall_app.design.records import Slot


UNMAPPED = {"cut_stone", "ursulas_days", "cart_days", "crew_hours", "long_poles",
            "meals, for each day table_way was grown, as r_grown_margin", "meals inside the larder"}
"""Words the sheets use as a cost or a gift that targets-*.jsonl has no row for. Each row that lands takes its word out."""


@cache
def files() -> dict[str, str]:
    return {str(p.relative_to(SHEETS)): p.read_text(encoding="utf-8") for p in SHEETS.rglob("*.json*")}


@cache
def compiled() -> tuple[Catalogue, tuple[str, ...]]:
    return compile_found(files())


def test_every_fault_is_a_word_with_no_target() -> None:
    problems = [p for p in compiled()[1] if "KeyError" not in p]
    assert {m[1] for p in problems if (m := re.search(r"no (?:target for cost|store) '(.*)'$", p))} == UNMAPPED
    assert all(re.search(r"no (?:target for cost|store) '", p) for p in problems)


def test_counts_and_texts_are_the_sheets() -> None:
    made, problems = compiled()
    sheets = sheet_model.load(SHEETS)
    # A question's own state has its id, and compiles whatever is wrong with the question.
    faulty = {p.split(":")[0].partition("/")[2] for p in problems}
    raw = {kind: [r["id"] for s in sheets for r in s[kind]] for kind in ("states", "beats", "offers", "play")}
    got = {"states": made.states, "beats": made.beats, "offers": made.questions, "play": made.cards}
    counts = {kind: len(ids) for kind, ids in got.items()} | {"lines": len(made.line_ids), "sums": len(made.sums)}
    print(counts)
    for kind, ids in raw.items():
        assert ids and list(got[kind]) == [i for i in ids if kind == "states" or i not in faulty], kind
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
