"""A journal line's `mark` through the compile (design 84)."""
import json

from tests.design.design_sheets import files

from ashfall_app.design.compile.build import compile_found
from ashfall_app.design.records import LineMark, Slot

PATH = "i-0/lines.jsonl"


def compiled(*wrong: tuple[str, str]):
    """The sheets with each `mark` on a line of i-0 in its slot, the chatter and lines unread so that it is quick, and what
    the compile says of them."""
    found = {p: "" if "/lines" in p and p != PATH else text for p, text in files().items()}
    records = [json.loads(line) for line in found[PATH].splitlines() if line.strip()]
    names: list[str] = []
    for slot, mark in wrong:
        at = next(i for i, r in enumerate(records) if r["in"] == slot and r["id"] not in names)
        names.append(records[at]["id"])
        records[at] = records[at] | {"mark": mark}
    found[PATH] = "\n".join(json.dumps(r) for r in records)
    return names, *compile_found(found)


def test_a_journal_lines_mark_is_kept():
    [name], made, told = compiled(("journal", "soot"))
    assert not [t for t in told if f"/{name}: " in t]
    assert [x.mark for x in made.lines[Slot.JOURNAL] if x.id == name] == [LineMark.SOOT]


def test_a_mark_that_is_none_of_the_four_is_refused():
    names, _, told = compiled(("journal", "tar"), ("journal", "ink"), ("goal", "blood"))
    for name in names:
        assert any(f"/{name}: " in t for t in told), (name, told[:5])
