"""What each option of a setting costs to pick now, for one that a line of the season's bill lowers."""
from collections.abc import Iterable, Mapping

from ....design.conditions import Value
from ....design.ids import StateId
from ....economy.bill.lowered import line_of, raising
from ....economy.bill.paying import lacking
from ....economy.limits.floors import spare
from ...actions import Refusal, Why
from ...views.settings import OptionCost
from ..desk import Desk


def costs(d: Desk, state: StateId, options: Iterable[Value]) -> Mapping[Value, OptionCost]:
    """Those that cost something."""
    town, line, out = d.at.town, line_of(d.catalogue, state), dict[Value, OptionCost]()
    if line is None:
        return out
    for value in options:
        cost = raising(town, line, value)
        if cost.stores:
            short = lacking(town, line, cost)
            out[value] = OptionCost(tuple((store, n, spare(town, store)) for store, n in cost.stores.items()),
                                    Refusal(Why.SHORT, short=tuple(short.items())) if short else None)
    return out
