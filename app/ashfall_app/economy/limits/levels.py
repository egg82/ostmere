"""States that an amount sets: a store, a skill's level, or a card that runs. What is read, how it stands against the state's two
levels, and the marks the loop stops at."""
import math
from collections.abc import Callable, Mapping
from fractions import Fraction

from ...design.catalogue import Catalogue
from ...design.ids import StateId
from ...design.records import Level, Measures
from ...engine.core.ids import CardId, SkillId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..shares import NONE, Table
from ..skills.tops import NEW, reach
from ..stores import Town, amount_in

type Reading = Callable[[Town, Table, str], int | None]


def _store(town: Town, _: Table, of: str) -> int:
    return amount_in(town.economy, StoreId(of))


def _skill(town: Town, _: Table, of: str) -> int:
    return reach(town.economy.skills.get(SkillId(of), NEW), town.plan.catalogue.effects).level


def _running(town: Town, table: Table, of: str) -> int:
    state = town.economy.cards.get(CardId(of))
    return int(table.hands.get(CardId(of), NONE) > 0 or state is not None and (state.trip is not None or state.ends is not None))


def _need(_town: Town, _table: Table, _of: str) -> None:
    """The seam for item F1e. None: nothing measures it, and a state on it doesn't hold."""
    return None


READINGS: Mapping[Measures, tuple[Reading, int]] = {
    Measures.STORE: (_store, QUANTITY_SCALE), Measures.SKILL: (_skill, 1), Measures.RUNNING: (_running, 1), Measures.NEED: (_need, 1)}
"""What each is read as, and how many of that make one of the sheets'."""


def _marks(level: Level) -> tuple[int, int]:
    """The least reading above the level that sets the state and above the one that ends it, for `at_most`. Else the least that is
    at each."""
    scale = READINGS[level.measures][1]

    def mark(amount: Fraction) -> int:
        return math.floor(amount * scale) + 1 if level.at_most else math.ceil(amount * scale)
    return mark(level.level), mark(level.level if level.ends is None else level.ends)


def _holds(town: Town, table: Table, state: StateId, level: Level) -> bool:
    there = READINGS[level.measures][0](town, table, level.of)
    if there is None:
        return False
    mark = _marks(level)[1 if state in town.economy.tallies else 0]
    return there < mark if level.at_most else there >= mark


def held(town: Town, table: Table) -> dict[StateId, bool]:
    return {state: _holds(town, table, state, level) for state, level in town.plan.catalogue.levels.items()}


def kept(town: Town, table: Table) -> dict[str, int]:
    """A tally by the state's own name while it holds, for one whose end is not where it is set."""
    return {state: 1 for state, level in town.plan.catalogue.levels.items() if level.ends is not None and _holds(town, table, state, level)}


def turns(catalogue: Catalogue) -> list[tuple[StoreId, int]]:
    """Every mark of a store. A skill's level and a card's hands change only at an event the loop has already."""
    return [(StoreId(level.of), mark) for level in catalogue.levels.values() if level.measures is Measures.STORE for mark in _marks(level)]
