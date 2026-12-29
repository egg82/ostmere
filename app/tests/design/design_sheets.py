"""The sheets under content/reset, read once a process: every condition, and what conditions are read against. A spot's
`when` is words for a person as often as a condition (a stretch's name, "from ..."), and no reader parses it, so that
file is left out."""
import gc
import json
import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

import sheet_model

from ashfall_app.design import parse
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.build import compile_found
from ashfall_app.design.conditions import Cases, Case, Condition, Value
from ashfall_app.design.ids import StateId
from ashfall_app.design.records import StateDef, StateKind
from tools.compile_sheets import tables

SHEETS = Path(__file__).resolve().parents[3] / "content" / "reset" / "sheets"
FIELDS = ("when", "until", "opens", "ends", "fixed", "odds_known", "retired_by", "joins", "leaves", "held", "waits", "bill_from", "again", "rim_from", "rim_dunes")
"""The fields whose text is a condition."""
AGAIN = re.compile(r"night|tap|season:\w+")
"""A card's `again` may name a time of day, a season or a tap instead."""


@cache
def files() -> dict[str, str]:
    sheets = {str(p.relative_to(SHEETS)): p.read_text(encoding="utf-8") for p in SHEETS.rglob("*.json*")}
    return sheets | tables()


@cache
def loaded() -> tuple[sheet_model.Sheet, ...]:
    """The same sheets as the sheet tools read them, once a process. Nobody changes them."""
    return tuple(sheet_model.load(SHEETS))


@cache
def compiled_found() -> tuple[Catalogue, tuple[str, ...]]:
    """The real sheets' one compile in a process, which every suite shares, and its faults. Nothing of it is ever garbage, and
    the collector's walks over it are a fifth of the compile's time."""
    gc.disable()
    try:
        return compile_found(files())
    finally:
        gc.freeze()
        gc.enable()


def compiled() -> Catalogue:
    """Every record compiled, without the requirements' checks: test_catalogue_checks.py runs each of those on its own."""
    made, problems = compiled_found()
    assert not problems, "\n".join(problems)
    return made


type Json = Mapping[str, Json] | list[Json] | str | int | float | None


@dataclass
class Design:
    sheets: list[sheet_model.Sheet]
    conditions: dict[str, str]
    """Each distinct condition text, and the stretch folder that has it first."""
    reader: sheet_model.Run
    """A run with the sheets taken in: its rules, fixed states, scenes' whens and cards' stage counts."""
    rules: dict[str, Cases[Value]]
    whens: dict[str, Condition]
    states: dict[StateId, StateDef]


def _texts(record: Json) -> Iterator[str]:
    if isinstance(record, Mapping):
        for key, value in record.items():
            if key in FIELDS and isinstance(value, str) and not (key == "again" and AGAIN.fullmatch(value)):
                yield value
            else:
                yield from _texts(value)
    elif isinstance(record, list):
        for value in record:
            yield from _texts(value)


def _records() -> Iterator[tuple[str, Any]]:
    """Every record of every file, with the folder it stands in ("" beside the stretches' folders)."""
    for path in sorted(SHEETS.rglob("*.json*")):
        folder = path.parent.name if path.parent != SHEETS else ""
        text = path.read_text(encoding="utf-8")
        for line in [text] if path.suffix == ".json" else text.splitlines():
            if line.strip() and path.stem != "spots":
                yield folder, json.loads(line)


def _state(record: dict[str, Any]) -> StateDef:
    kind = StateKind(record["kind"])
    rule = tuple(Case(parse.parse(r["when"]), r["value"]) for r in record["rule"]) if "rule" in record else None
    return StateDef(StateId(record["id"]), kind, tuple(record.get("values", ())), record.get("start"), rule)


@cache
def design() -> Design:
    sheets = [*loaded()]
    order = {sheet.id: n for n, sheet in enumerate(sheets)}
    found: dict[str, str] = {}
    for folder, record in sorted(_records(), key=lambda r: order.get(r[0], len(order))):
        for text in _texts(record):
            found.setdefault(text, folder)
    reader = sheet_model.Run()
    reader.add(sheets)
    states = {StateId(s["id"]): _state(s) for sheet in sheets for s in sheet["states"]}
    for name, kind, start in (("away", StateKind.COUNT, 0), ("just_back", StateKind.FLAG, False)):
        states[StateId(name)] = StateDef(StateId(name), kind, (), start, None)
    rules = {str(i): s.rule for i, s in states.items() if s.rule is not None}
    whens = {beat: parse.parse(when) for beat, when in reader.whens.items()}
    return Design(sheets, found, reader, rules, whens, states)
