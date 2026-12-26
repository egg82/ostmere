"""What comes once in seven dawns, in whole lots (EN164): the rates by the week `for` a state, which says how many lots. The rates of
one state are one lot's, so that it is paid for as it comes."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.catalogue import Catalogue
from ...design.effects import Effect, StateTarget
from ...design.ids import EffectId, StateId
from ...design.until_change.same import Same
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..changes import shift
from ..limits.floors import spare
from ..limits.kinds import by_lots
from ..limits.pot import dry
from ..state import Economy
from ..stores import Town, acts, amounts, number_of

CAME = "came:"
"""A tally by state: the dusk of the day its last lots came."""
SEVEN_DAYS = 7 * 86_400
_LOTS: Same[Mapping[StateId, tuple[Effect, ...]]] = Same()


def came(town: Town, state: StateId) -> Economy:
    """The lots that are due, as many as are set and can be paid for. They are asked for at a dawn, and as the number is set."""
    economy, mark = town.economy, CAME + state
    if mark in economy.tallies and economy.dusk - economy.tallies[mark] < SEVEN_DAYS:
        return economy
    if state not in _lots(town):
        return economy
    wanted, moves = _set(town, state)
    paid = (spare(town, store) // int(-n * QUANTITY_SCALE / wanted) for _, store, n in moves if n < 0)
    if not (lots := min((wanted, *paid))):
        return economy
    for _, store, n in moves:
        town = replace(town, economy=shift(town, store, int(n * lots * QUANTITY_SCALE / wanted)))
    return replace(town.economy, tallies={**town.economy.tallies, mark: economy.dusk})


def every_week(town: Town) -> Economy:
    for state in _lots(town):
        town = replace(town, economy=came(town, state))
    return town.economy


def on_order(town: Town) -> tuple[tuple[EffectId, StoreId, Fraction], ...]:
    """What a week's lots come to in each store as the number stands, below 0 for out of it. For the stores page alone."""
    return tuple(move for state in _lots(town) for move in _set(town, state)[1])


def _lots(town: Town) -> Mapping[StateId, tuple[Effect, ...]]:
    """Each lot's rates, by the state that says how many there are."""
    return _LOTS.of(town.plan.catalogue, lambda: _by_state(town.plan.catalogue))


def _by_state(catalogue: Catalogue) -> Mapping[StateId, tuple[Effect, ...]]:
    out: dict[StateId, tuple[Effect, ...]] = {}
    for effect in catalogue.effects.values():
        for target in effect.each if by_lots(effect) else ():
            if isinstance(target, StateTarget):
                out[target.state] = (*out.get(target.state, ()), effect)
    return out


def _set(town: Town, state: StateId) -> tuple[int, tuple[tuple[EffectId, StoreId, Fraction], ...]]:
    """How many lots are set, and what they all move. None of them while the pot is dry."""
    rates = tuple(e for e in _lots(town).get(state, ()) if acts(town, e))
    wanted = int(number_of(town, (StateTarget(state),))) if rates and not dry(town) else 0
    return wanted, tuple((e.id, store, n) for e in rates if wanted for store, n in amounts(town, e))
