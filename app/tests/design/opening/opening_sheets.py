"""The opening's records, of the stretch `i-0`."""
import json
from functools import cache
from typing import Any

from tests.design.design_sheets import SHEETS
from tests.design.test_compile_sheets import files

OPENING = SHEETS / "i-0"
OWED = SHEETS.parent / "opening"
"""Where `owed.jsonl` stands, which no compiler reads: what no sheet has a field for."""
NEW_NAMES = {"scavenge": "scavenge_opening", "walk_out": "walk_out_opening", "o_cart": "o_cart_opening"}
"""Main's names that the sheets had to change."""
type Row = dict[str, Any]


@cache
def rows(kind: str) -> tuple[Row, ...]:
    folder = OWED if kind == "owed" else OPENING
    return tuple(json.loads(line) for line in (folder / f"{kind}.jsonl").read_text(encoding="utf-8").splitlines())


def first_two() -> dict[str, str]:
    """The sheets with no stretch after `i-1`: enough for a play of the opening, in a tenth of the time."""
    return {path: text for path, text in files().items() if "/" not in path or path.split("/")[0] in ("i-0", "i-1")}
