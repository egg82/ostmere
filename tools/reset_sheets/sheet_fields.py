"""Check the fields a build reads against the lists they come from: pages, pictures, spots and the vocabulary of what a rate acts on."""
from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path

from sheet_model import Record, Sheet
from sheet_standing import problems as standing

PLAYS = ("once", "bed", "music", "silence", "stop")


def _list(root: Path, name: str) -> list[Record]:
    return [json.loads(line) for line in (root / name).read_text(encoding="utf-8").splitlines() if line.strip()]


def problems(sheets: list[Sheet], root: Path) -> list[str]:
    pages, pictures = {p["place"] for p in _list(root, "pages.jsonl")}, {p["picture"] for p in _list(root, "pictures.jsonl")}
    spots, words = {s["id"] for s in _list(root, "spots.jsonl")}, defaultdict[str, set[str | None]](set)
    for word in _list(root, "acts-vocabulary.jsonl"):
        words[word["field"]].add(word["value"])
    out, rates = list[str](), set[str]()
    for sheet in sheets:
        rates |= {f"{sheet.id}/{r['id']}" for r in sheet["rates"]}
        out += [f"{sheet.id}: {x}" for x in (*_places(sheet, pages, pictures, spots), *_acts(sheet, words, rates))]
    ui = _list(root, "ui-words.jsonl")
    return out + standing(sheets, ui, {w["id"] for w in ui if w["kind"] == "skill"})


def _places(sheet: Sheet, pages: set[str], pictures: set[str], spots: set[str]) -> Iterator[str]:
    for kind in ("beats", "offers", "play"):
        yield from (f"{kind} {r['id']}: no page called {r.get('place')}" for r in sheet[kind] if r.get("place") not in pages)
    yield from (f"beats {b['id']}: no picture called {b.get('backdrop')}" for b in sheet["beats"] if b.get("backdrop") not in pictures)
    sides: list[tuple[str, Record]] = [(p["person"], p[side]) for p in sheet["people"] for side in ("day", "night") if p[side]]
    for who, side in [*sides, *((s["id"], s) for s in sheet["scene"])]:
        spot: str | list[Record] | None = side.get("spot")
        cases: list[str | None] = [c["spot"] for c in spot] if isinstance(spot, list) else [spot]
        yield from (f"{who}: no spot called {c}" for c in cases if c not in spots)
    yield from (f"screen {s['id']}: a sound can't play as {s.get('plays')}" for s in sheet["screen"] if "sound" in s and s.get("plays") not in PLAYS)


def _acts(sheet: Sheet, words: dict[str, set[str | None]], rates: set[str]) -> Iterator[str]:
    paid: list[tuple[str, list[Record]]] = [(f"card {c['id']}", c.get("pays") or list[Record]()) for c in sheet["play"]]
    pays = [(name, p) for name, entries in paid for p in entries]
    for name, record in [*((f"rate {r['id']}", r) for r in sheet["rates"]), *pays]:
        acts: Record = record.get("acts") or Record()
        for key in ("on", "op", "of"):
            if (key == "on" or key in acts) and acts.get(key) not in words[key]:
                yield f"{name}: {key} {acts.get(key)} isn't in the vocabulary"
        yield from (f"{name}: takes over {r}, which isn't an earlier rate" for r in record.get("takes_over", list[str]()) if r not in rates)
        if record.get("amount") is None:
            yield f"{name}: no amount"
