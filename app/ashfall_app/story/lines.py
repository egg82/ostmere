"""Which version of a line plays (EN71), and a line as the player sees it."""
from collections.abc import Mapping
from itertools import groupby

from ..design.catalogue import Catalogue
from ..design.conditions import Facts
from ..design.ids import BUILT
from ..design.records import Line, Slot
from ..engine.core.ids import CardId, StoreId


def speaks(line: Line, facts: Facts) -> bool:
    """Its `when` holds, and nothing hushes it (EN12)."""
    return facts.holds(line.hush) and facts.holds(line.when)


def versions(catalogue: Catalogue, where: Slot | str, facts: Facts) -> tuple[Line, ...]:
    """For each `seq`, the first version that holds."""
    by_seq = groupby(catalogue.lines.get(where, ()), key=lambda line: line.seq)
    held = (next((line for line in group if speaks(line, facts)), None) for _, group in by_seq)
    return tuple(line for line in held if line is not None)


def fill(line: Line, facts: Facts, moved: Mapping[StoreId, int], built: tuple[CardId, ...]) -> str:
    """The seam for item E9 (EN73): until then a line's blanks stand as written, but for an empty `{built}`. `moved` is what its
    scene's gives and takes come to, and `built` what coming home names."""
    empty = [] if built else [name for name, blank in line.blanks.items() if any(case.value == BUILT for case in blank.sum)]
    if not empty:
        return line.text
    text = line.text
    for name in empty:
        text = text.replace(f"{{{name}}}", "")
    return " ".join(text.split())
