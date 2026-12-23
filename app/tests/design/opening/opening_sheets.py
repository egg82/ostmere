"""The opening's records, which wait in content/reset/opening until the engine can play them."""
import json
from functools import cache
from typing import Any

from tests.design.design_sheets import SHEETS
from tests.design.test_compile_sheets import files

OPENING = SHEETS.parent / "opening"
OWED = ("owed.jsonl", "carried-owed.jsonl")
"""Read by no compiler: what no sheet has a field for, and rows of carried.jsonl that name what the opening hasn't got yet."""
type Row = dict[str, Any]


@cache
def rows(kind: str) -> tuple[Row, ...]:
    return tuple(json.loads(line) for line in (OPENING / f"{kind}.jsonl").read_text(encoding="utf-8").splitlines())


def with_the_opening() -> dict[str, str]:
    """The sheets as they will be: the opening is `i-0`, and `i-1` opens as it ends."""
    found = files() | {f"i-0/{p.name}": p.read_text(encoding="utf-8") for p in OPENING.iterdir() if p.name not in OWED}
    first = json.loads(found["i-1/stretch.json"]) | {"opens": json.loads(found["i-0/stretch.json"])["ends"]}
    return found | {"i-1/stretch.json": json.dumps(first)}
