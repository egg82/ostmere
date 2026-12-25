"""Whether what a rule waits on, or what ends an entry of the queue, is something the game has."""
from math import inf

from ...design.ids import StateId
from ...engine.core.ids import StoreId
from ..hands.days import Mark, NeedIs, Otherwise, Rule, SeasonIs, OnStore, ShareMark, SkillAt, StoreAt, StoreShare, TapRule, Until
from ..needs.cures import cures, opened
from ..skills.tops import lift_of
from ..stores import Town

WHOLE = 10_000
SEASON = StateId("season")


def has_room(town: Town, store: StoreId) -> bool:
    """The game shows it and it has a cap."""
    return store in town.plan.catalogue.shown_stores and store not in town.plan.uncapped


def rule_fits(town: Town, rule: Rule) -> bool:
    catalogue = town.plan.catalogue
    match rule.when:
        case OnStore(store, over, at, until):
            return has_room(town, store) and _marks_fit(over, at, until)
        case SeasonIs(season):
            return SEASON in catalogue.states and season in catalogue.states[SEASON].values
        case NeedIs(state):
            return any(told.state == state and (not isinstance(rule, TapRule) or cures(town, need, catalogue.cards[rule.card])) for need, told in opened(town))
        case Otherwise():
            return True


def _marks_fit(over: bool, at: Mark, until: Mark) -> bool:
    """Two marks of one unit are compared. Of two units, which is the further depends on the room, so each is checked by itself."""
    (at_n, at_top), (until_n, until_top) = (_within(mark) for mark in (at, until))
    if not (0 <= at_n <= at_top and 0 <= until_n <= until_top):
        return False
    return type(at) is not type(until) or (until_n <= at_n if over else until_n >= at_n)


def _within(mark: Mark) -> tuple[int, float]:
    return (mark.share_bp, WHOLE) if isinstance(mark, ShareMark) else (mark.units, inf)


def until_fits(town: Town, until: Until) -> bool:
    match until:
        case StoreAt(store, level):
            return store in town.plan.catalogue.shown_stores and level >= 0
        case StoreShare(store, share_bp):
            return has_room(town, store) and 0 < share_bp <= WHOLE
        case SkillAt(skill, level):
            return level > 0 and any(lift_of(effect) == skill for effect in town.plan.lifts)
