"""What comes once in seven dawns, in whole lots (EN164): the rates by the week `for` a state, which says how many lots. The rates of
one state are one lot's, so that it is paid for as it comes."""
from dataclasses import replace
from fractions import Fraction

from ...design.effects import StateTarget
from ...design.ids import EffectId, StateId
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..changes import shift
from ..limits.floors import spare
from ..limits.pot import dry
from ..state import Economy
from ..stores import Town, acts, amounts, number_of

CAME = "came:"
"""A tally by state: the dusk of the day its last lots came."""
SEVEN_DAYS = 7 * 86_400


def came(town: Town, state: StateId) -> Economy:
    """The lots that are due, as many as are set and can be paid for. They are asked for at a dawn, and as the number is set."""
    economy, mark = town.economy, CAME + state
    if mark in economy.tallies and economy.dusk - economy.tallies[mark] < SEVEN_DAYS:
        return economy
    wanted, moves = _set(town, state)
    paid = (spare(town, store) // int(-n * QUANTITY_SCALE / wanted) for _, store, n in moves if n < 0)
    if not (lots := min((wanted, *paid))):
        return economy
    for _, store, n in moves:
        town = replace(town, economy=shift(town, store, int(n * lots * QUANTITY_SCALE / wanted)))
    return replace(town.economy, tallies={**town.economy.tallies, mark: economy.dusk})


def every_week(town: Town) -> Economy:
    for state in town.plan.weekly:
        town = replace(town, economy=came(town, state))
    return town.economy


def on_order(town: Town) -> tuple[tuple[EffectId, StoreId, Fraction], ...]:
    """What a week's lots come to in each store as the number stands, below 0 for out of it. For the stores page alone."""
    return tuple(move for state in town.plan.weekly for move in _set(town, state)[1])


def _set(town: Town, state: StateId) -> tuple[int, tuple[tuple[EffectId, StoreId, Fraction], ...]]:
    """How many lots are set, and what they all move. None of them while the pot is dry."""
    rates = tuple(e for e in town.plan.weekly[state] if acts(town, e))
    wanted = int(number_of(town, (StateTarget(state),))) if rates and not dry(town) else 0
    return wanted, tuple((e.id, store, n) for e in rates if wanted for store, n in amounts(town, e))
