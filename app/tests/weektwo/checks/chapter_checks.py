"""Each chapter's check parameters, one row per chapter in chapters.toml beside this: what its checks, readouts and shards
read that its play does not. The rows are out of every key (keys.py), so a change to one replays nothing; tools/pr_plan.py
reruns the checks of each chapter whose row changed (`digests`). A new chapter is a row at the end: the conftest's
fixtures, verdicts, the report, the rebased saves and the shards are built from keys.ORDER and these rows."""
import hashlib
import json
import tomllib
from pathlib import Path
from typing import Any

from tests.weektwo import keys

TABLE = Path(__file__).with_name("chapters.toml")
TABLE_PATH = str(TABLE.relative_to(keys.APP.parent))
"""The table's path from the repository root, where tools/pr_plan.py reads a base's."""


def rows_of(text: str) -> dict[str, dict[str, Any]]:
    return {str(r["name"]): r for r in tomllib.loads(text)["chapter"]}


ROWS = rows_of(TABLE.read_text())
EDGE = keys.ORDER[-1]
"""The last chapter, the edge of written content: the checks that read the whole game so far play it."""
EDGE_C = f"{EDGE}-typical-c"
"""The edge chapter's shard for the past-edge check alone (checks/test_weektwo_past_edge.py), which moves with the edge."""
EDGE_B = ("typical", "whenever")
"""The routes whose edge walks (goals, pacing) run in the edge chapter's "-b" shard of the route, beside the build."""


def row(chapter: str) -> dict[str, Any]:
    return ROWS[chapter]


def lands(chapter: str) -> tuple[str, ...]:
    return tuple(str(b) for b in row(chapter)["lands"])


def edge_b(route: str) -> str | None:
    """The shard the edge walk of `route` runs in, or None for the route's own."""
    return f"{EDGE}-{route}-b" if route in EDGE_B else None


def rebased_in(chapter: str) -> str:
    """The chapter whose shard runs the test reading `chapter`'s rebased save: the next one unless the row names one."""
    return str(row(chapter).get("rebased_in") or keys.ORDER[keys.ORDER.index(chapter) + 1])


def digests(text: str) -> dict[str, str]:
    """Each chapter's row of a table's text, hashed."""
    return {c: hashlib.sha256(json.dumps(r, sort_keys=True).encode()).hexdigest() for c, r in rows_of(text).items()}
