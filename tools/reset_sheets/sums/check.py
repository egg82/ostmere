"""Every blank in a line is worked out: by its row in sums*.jsonl, or by the state, stage, input or price its fill names."""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING

from sheet_model import Record, Sheet, shared

from ashfall_app.design.sum_index import Bad, Index
from ashfall_app.design.sum_language import parse

if TYPE_CHECKING:
    from sheet_check import Names

Blank = tuple[str, str]
"""A stretch and a fill's `from`: what a row of sums*.jsonl is joined on."""


def _fills(line: Record) -> dict[str, str | Record]:
    fills: dict[str, str | Record] = line.get("fills") or {}
    return fills


def blanks(sheets: list[Sheet]) -> dict[Blank, list[str]]:
    """Each blank that needs a sum, and the lines that have it."""
    out: dict[Blank, list[str]] = {}
    for sheet in sheets:
        for line in sheet["lines"]:
            for fill in _fills(line).values():
                if isinstance(fill, dict) and "people" not in fill:
                    out.setdefault((sheet.id, str(fill.get("from"))), []).append(line["id"])
    return out


def problems(sheets: list[Sheet], names: Names, root: Path) -> list[str]:
    """`names` has taken in every one of `sheets`."""
    index = Index(sheets, shared(root, "ui-words"), [n["name"] for n in shared(root, "sum-names")], names.people)
    rows, needed = shared(root, "sums"), blanks(sheets)
    had = Counter((str(r.get("stretch")), str(r.get("from"))) for r in rows)
    out = [f"{s}: sum {f!r} is declared {n} times" for (s, f), n in had.items() if n > 1]
    out += [f"{s}: line {ids[0]}: no sum for {f!r} ({len(ids)} line(s))" for (s, f), ids in needed.items() if (s, f) not in had]
    loaded = {s.id for s in sheets}
    whole = len(sheets) == len(list(root.glob("*/stretch.json")))
    for row in rows:
        stretch, words = str(row.get("stretch")), str(row.get("from"))
        if stretch not in loaded and not whole:
            continue
        ids = needed.get((stretch, words))
        where = f"{stretch}: sum {words!r}" + (f" (line {ids[0]})" if ids else "")
        if not ids:
            out.append(f"{where}: no line has that blank")
        out += [f"{where}: {x}" for x in _sum(row.get("source"), index, names)]
        if row.get("as") == "noun":
            out.append(f"{where}: `noun` names no noun: write noun:<word>")
    for sheet in sheets:
        for line in sheet["lines"]:
            for blank, fill in _fills(line).items():
                if not isinstance(fill, dict):
                    out += [f"{sheet.id}: line {line['id']}: {{{blank}}}: {x}" for x in _direct(fill, index)]
    return out


def _sum(source: str | list[Record] | None, index: Index, names: Names) -> Iterator[str]:
    """A sum, or a list of {"when", "source"} whose last always holds."""
    if not source:
        yield "no sum"
        return
    listed: list[Record] = source if isinstance(source, list) else [{"when": "always", "source": source}]
    for case in listed:
        yield from names.wrong(case["when"])
        try:
            parse(case["source"], index)
        except Bad as e:
            yield str(e)
    if listed[-1]["when"] != "always":
        yield "no sum that always fits"


def _direct(fill: str, index: Index) -> Iterator[str]:
    """A fill that is its own sum: a state, stage:, input:, cost:, or the list of what was built."""
    kind, colon, _ = fill.partition(":")
    if not colon:
        if fill != "built" and fill != "away" and fill not in index.states:
            yield f"no state called {fill!r}"
    elif kind not in ("stage", "input", "cost"):
        yield f"a fill can't be {fill!r}"
    else:
        try:
            index.check(fill)
        except Bad as e:
            yield str(e)
