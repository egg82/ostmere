"""Which version of a line plays, and how its numbers are said."""
from __future__ import annotations

from collections.abc import Iterable

import sheet_conditions as conditions
from sheet_model import Record, Run

SMALL = ("no one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
         "eighteen nineteen").split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def holds(when: str, run: Run) -> bool:
    return conditions.parse(when).holds(run)


def spoken(n: int) -> str:
    """A number as somebody says it."""
    if n < 20:
        return SMALL[n]
    return TENS[n // 10] + (f"-{SMALL[n % 10]}" if n % 10 else "") if n < 100 else str(n)


def picked(lines: Iterable[Record], run: Run) -> list[Record]:
    """One line a `seq`, in order: the first whose `when` holds."""
    out: dict[int, Record] = {}
    for line in lines:
        if line["seq"] not in out and holds(line["when"], run):
            out[line["seq"]] = line
    return [out[n] for n in sorted(out)]
