"""The opening's records, which wait in content/reset/opening until the engine can play them."""
import json
from functools import cache
from typing import Any

from tests.design.design_sheets import SHEETS
from tests.design.test_compile_sheets import files

OPENING = SHEETS.parent / "opening"
LISTS = ("thresholds.jsonl", "owed.jsonl")
"""Read by no compiler: the levels that set a state, and what no sheet has a field for."""
type Row = dict[str, Any]


@cache
def rows(kind: str) -> tuple[Row, ...]:
    return tuple(json.loads(line) for line in (OPENING / f"{kind}.jsonl").read_text(encoding="utf-8").splitlines())


def with_the_opening() -> dict[str, str]:
    """The sheets as they will be: the opening is `i-0`, and `i-1` opens as it ends. The engine doesn't read `"lands": "now"` yet, so
    a scene stands here as one for the next visit: left as it is, it wouldn't compile, and nothing else in it would be checked."""
    found = files() | {f"i-0/{p.name}": p.read_text(encoding="utf-8") for p in OPENING.iterdir() if p.name not in LISTS}
    scenes = [r | {"lands": "visit"} if r["lands"] == "now" else r for r in rows("beats")]
    found["i-0/beats.jsonl"] = "\n".join(json.dumps(r) for r in scenes)
    first = json.loads(found["i-1/stretch.json"]) | {"opens": json.loads(found["i-0/stretch.json"])["ends"]}
    return found | {"i-1/stretch.json": json.dumps(first)}
