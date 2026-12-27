"""States that an amount sets: a store, a skill's level, a card that runs, or the rules of a crew. What is read, how it stands against the state's two
levels, and the marks the loop stops at."""
import math
from collections.abc import Callable, Mapping
from fractions import Fraction
from functools import cache

from ...design.catalogue import Catalogue
from ...design.ids import CrewId, StateId
from ...design.parts.levels import Level, Measures
from ...engine.core.ids import CardId, SkillId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..shares import NONE, Table
from ..skills.tops import HOUR, NEW, reach
from ..settling.spans import reaches
from ..needs import town as town_needs
from ..stores import Town, amount_in, cap
from .pot import NO_MEAL, dry

type Reading = Callable[[Town, Table, str], int]


def _store(town: Town, _: Table, of: str) -> int:
    return amount_in(town.economy, StoreId(of))


def _skill(town: Town, _: Table, of: str) -> int:
    return reach(town.economy.skills.get(SkillId(of), NEW), town.plan.catalogue.effects).level


def _practice(town: Town, _: Table, of: str) -> int:
    return town.economy.skills.get(SkillId(of), NEW).work.start_value


def _running(town: Town, table: Table, of: str) -> int:
    state = town.economy.cards.get(CardId(of))
    return int(table.hands.get(CardId(of), NONE) > 0 or state is not None and (state.trip is not None or state.ends is not None))


def _rules(town: Town, _: Table, of: str) -> int:
    from ..hands.people import day_key  # deferred: people -> cards -> ... -> measures -> levels
    day = town.economy.days.get(day_key(town, CrewId(of)))
    return len(day.made) if day else 0


READINGS: Mapping[Measures, tuple[Reading, int]] = {
    Measures.STORE: (_store, QUANTITY_SCALE), Measures.SKILL: (_skill, 1), Measures.PRACTICE: (_practice, HOUR),
    Measures.RUNNING: (_running, 1), Measures.NEED: (_store, QUANTITY_SCALE), Measures.RULES: (_rules, 1)}
"""What each is read as, and how many of that make one of the sheets'."""


@cache
def _marks(level: Level) -> tuple[int, int]:
    """The least reading above the level that sets the state and above the one that ends it, for `at_most`. Else the least that is
    at each."""
    scale = READINGS[level.measures][1]

    def mark(amount: Fraction) -> int:
        return math.floor(amount * scale) + 1 if level.at_most else math.ceil(amount * scale)
    return mark(level.level), mark(level.level if level.ends is None else level.ends)


def _holding(town: Town, table: Table, levels: Mapping[StateId, Level]) -> set[StateId]:
    """Many levels are of one skill or store, so each of those is read once."""
    read, out = dict[tuple[Measures, str], int](), set[StateId]()
    for state, level in levels.items():
        of = (level.measures, level.of)
        there = read[of] if of in read else read.setdefault(of, READINGS[level.measures][0](town, table, level.of))
        mark = _marks(level)[1 if state in town.economy.tallies else 0]
        if there < mark if level.at_most else there >= mark:
            out.add(state)
    return out


def held(town: Town, table: Table, unread: frozenset[StateId] = frozenset()) -> dict[StateId, bool]:
    levels = _but_for(town.plan.catalogue.levels, unread)
    holding = _of_the_town(town, levels, _holding(town, table, levels))
    return {state: state in holding for state in levels}


def _of_the_town(town: Town, levels: Mapping[StateId, Level], holding: set[StateId]) -> set[StateId]:
    """From the hand-over on a need's state goes by the town's need of its name, and by no level."""
    if not town_needs.handed(town):
        return holding
    felt = town_needs.felt(town)
    return {state for state in levels if (state in felt if levels[state].measures is Measures.NEED else state in holding)}


def kept(town: Town, table: Table) -> dict[str, int]:
    """A tally by the state's own name while it holds, for one whose end is not where it is set, the dry pot's among them."""
    levels = {state: level for state, level in town.plan.catalogue.levels.items() if level.ends is not None}
    holding = _of_the_town(town, levels, _holding(town, table, levels))
    held = [*(state for state in levels if state in holding), *((NO_MEAL,) if dry(town) else ())]
    return {str(state): 1 for state in held}


def to_come(town: Town, table: Table) -> dict[StateId, tuple[int, bool]]:
    """When each state that a store or a need sets is next set or ends, if every rate stays as it is, and which of the two. One that never is isn't there."""
    out = dict[StateId, tuple[int, bool]]()
    for state, level in town.plan.catalogue.levels.items():
        store = StoreId(level.of)
        rate = table.rates.get(store, NONE)
        if level.measures not in (Measures.STORE, Measures.NEED) or not rate:
            continue
        there, mark = amount_in(town.economy, store), _marks(level)[1 if state in town.economy.tallies else 0]
        under = there < mark
        if under and mark > cap(town, store):
            continue
        at = reaches(rate, town.economy.time, (mark if under else mark - 1) - there)
        if at is not None:
            out[state] = at, under is not level.at_most
    return out


def _but_for(levels: Mapping[StateId, Level], unread: frozenset[StateId]) -> Mapping[StateId, Level]:
    return {state: level for state, level in levels.items() if state not in unread} if unread else levels


def turns(town: Town, unread: frozenset[StateId] = frozenset()) -> list[tuple[StoreId, int]]:
    """Every mark of a store. A skill's level, a card's hands and a crew's rules change only at an event the loop has already."""
    levels = _but_for(town.plan.catalogue.levels, unread).values()
    return [*((StoreId(level.of), mark) for level in levels if level.measures in (Measures.STORE, Measures.NEED) for mark in _marks(level)),
            *town_needs.turns(town)]


def practice(catalogue: Catalogue) -> list[tuple[SkillId, int]]:
    """Every mark of the work put into a skill, in hand-seconds."""
    return [(SkillId(level.of), mark) for level in catalogue.levels.values() if level.measures is Measures.PRACTICE for mark in _marks(level)]
