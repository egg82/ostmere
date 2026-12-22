"""What is wrong with the season's bill, `bill.jsonl` beside the stretches' folders."""
from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

from sheet_check import Names
from sheet_model import Record, Sheet

PAYS = ("turn", "day_10", "weekly")


def read(root: Path, name: str) -> list[Record]:
    return [json.loads(line) for line in (root / name).read_text(encoding="utf-8").splitlines() if line.strip()]


def problems(sheets: list[Sheet], root: Path) -> list[str]:
    words = {w["id"] for w in read(root, "ui-words.jsonl") if w["kind"] == "bill"}
    return check(sheets, read(root, "bill.jsonl"), words)


def check(sheets: list[Sheet], bill: list[Record], words: set[str]) -> list[str]:
    names, ids = Names(), set[str]()
    for sheet in sheets:
        names.add(sheet)
        ids |= {f"{sheet.id}/{r['id']}" for k in ("rates", "offers", "play") for r in sheet[k]}
    out = [f"bill {line['id']}: {w}" for line in bill for w in _line(line, names, ids)]
    out += [f"bill {line['id']}: no word for it" for line in bill if line["id"] not in words]
    return out + [f"bill {i} is declared {n} times" for i, n in Counter(line["id"] for line in bill).items() if n > 1]


def _line(line: Record, names: Names, ids: set[str]) -> Iterator[str]:
    for key in ("joins", "leaves"):
        yield from names.wrong(line[key] or "always")
    seasons: list[str] = line["seasons"]
    pays: list[str] = line["pays"]
    yield from (f"no season called {s}" for s in seasons if s not in names.values["season"])
    yield from (f"nothing is paid at {p}" for p in pays if p not in PAYS)
    unpaid: Record = line["unpaid"] or Record()
    yield from names.unset(line.get("sets", {}))
    yield from names.unset(unpaid.get("sets", {}))
    yield from (f"no state called {s!r}" for s in unpaid.get("holds", []) if s not in names.by["state"])
    back: str | list[str] | None = line["back"]
    if isinstance(back, str) and back not in ("pay", "answer"):
        yield f"nothing comes back by {back}"
    price: list[str] = line["price"]
    named = [*price, *unpaid.get("off", []), *unpaid.get("on", []), *(back if isinstance(back, list) else [])]
    yield from (f"no rate, offer or card called {i}" for i in named if i not in ids)
