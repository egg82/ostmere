"""What the unpaid lines of the bill do to the rest of the game until they are paid."""
from collections.abc import Set

from ...design.cards import BillLine
from ...design.catalogue import Catalogue
from ...design.ids import BillId


def unpaid(names: Set[BillId], catalogue: Catalogue) -> tuple[BillLine, ...]:
    return tuple(line for line in catalogue.bill if line.id in names)


def stopped(names: Set[BillId], catalogue: Catalogue) -> frozenset[str]:
    """The rates and cards that don't count now: what an unpaid line turns `off`, and what only an unpaid line turns `on`."""
    late = unpaid(names, catalogue)
    on = {str(name) for line in late for name in line.on}
    return frozenset({str(name) for line in late for name in line.off} | {str(name) for line in catalogue.bill for name in line.on} - on)
