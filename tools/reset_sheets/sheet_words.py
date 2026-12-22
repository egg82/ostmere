"""Which version of a line plays, and how its numbers are said."""
from __future__ import annotations

from collections.abc import Iterable

from sheet_model import Record, Run

SMALL = ("no one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
         "eighteen nineteen").split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def holds(when: str, run: Run) -> bool:
    return run.truth(when)


def spoken(n: int) -> str:
    """A number as somebody says it."""
    if n < 20:
        return SMALL[n]
    return TENS[n // 10] + (f"-{SMALL[n % 10]}" if n % 10 else "") if n < 100 else str(n)


def picked(slot: Iterable[list[Record]], run: Run) -> list[Record]:
    """One line of each list of versions: the first whose `when` holds."""
    firsts = (next((x for x in versions if run.truth(x["when"])), None) for versions in slot)
    return [x for x in firsts if x is not None]
