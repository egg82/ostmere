"""Whether what a rule waits on, or what ends an entry of the queue, is something the game has."""
from collections.abc import Set

from ...design.ids import StateId
from ...engine.core.ids import StoreId
from ..hands.days import (Mark, NeedIs, Otherwise, OnStore, Rule, RuleKind, SeasonIs, ShareMark, SkillAt, StoreAt, StoreShare, Until, Waits,
                          waits_of)
from ..needs.cures import opened
from ..skills.tops import lift_of
from ..stores import Town

WHOLE = 10_000
SEASON = StateId("season")
MOST_COUNTED = 2**53
"""Past it the page's numbers aren't exact (main's api/limits.py, MAX_GAME_SECOND)."""


def has_room(town: Town, store: StoreId) -> bool:
    """The game shows it and it has a cap."""
    return store in town.plan.catalogue.shown_stores and store not in town.plan.uncapped


def _takes(town: Town, store: StoreId, *marks: Mark) -> bool:
    """The game shows it, and a share is of a cap: a store with none has amounts alone (SC75)."""
    return store in town.plan.catalogue.shown_stores - town.plan.catalogue.finds and (has_room(town, store) or not any(isinstance(m, ShareMark) for m in marks))


def rule_fits(town: Town, rule: Rule, known: Set[RuleKind] = frozenset()) -> bool:
    """`known`: what the day's rules wait on already, which fits whatever it is."""
    return all(when in known or _waits_fit(town, when) for when in waits_of(rule)) and (rule.and_when is None or _two_fit(rule, rule.and_when))


def _two_fit(rule: Rule, second: Waits) -> bool:
    """Two different things."""
    return not isinstance(rule.when, Otherwise) and _of(rule.when) != _of(second)


def _of(when: Waits) -> tuple[type, str]:
    return type(when), when.store if isinstance(when, OnStore) else when.state if isinstance(when, NeedIs) else when.season


def _waits_fit(town: Town, when: RuleKind) -> bool:
    catalogue = town.plan.catalogue
    match when:
        case OnStore(store, over, at, until):
            return _takes(town, store, at, until) and _marks_fit(over, at, until)
        case SeasonIs(season):
            return SEASON in catalogue.states and season in catalogue.states[SEASON].values
        case NeedIs(state):
            return any(holding == state for holding, _ in opened(town))
        case Otherwise():
            return True


def _marks_fit(over: bool, at: Mark, until: Mark) -> bool:
    """Two marks of one unit are compared. Of two units, which is the further depends on the room, so each is checked by itself."""
    (at_n, at_top), (until_n, until_top) = (_within(mark) for mark in (at, until))
    if not (0 <= at_n <= at_top and 0 <= until_n <= until_top):
        return False
    return type(at) is not type(until) or (until_n <= at_n if over else until_n >= at_n)


def _within(mark: Mark) -> tuple[int, int]:
    return (mark.share_bp, WHOLE) if isinstance(mark, ShareMark) else (mark.units, MOST_COUNTED)


def until_fits(town: Town, until: Until) -> bool:
    match until:
        case StoreAt(store, level):
            return store in town.plan.catalogue.shown_stores and 0 <= level <= MOST_COUNTED
        case StoreShare(store, share_bp):
            return has_room(town, store) and 0 < share_bp <= WHOLE
        case SkillAt(skill, level):
            return 0 < level <= MOST_COUNTED and any(lift_of(effect) == skill for effect in town.plan.lifts)
