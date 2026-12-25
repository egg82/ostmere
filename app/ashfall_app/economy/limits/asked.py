"""Whether what a rule waits on, or what ends an entry of the queue, is something the game has."""
from ...design.ids import StateId
from ...engine.core.ids import StoreId
from ..hands.days import NeedIs, Otherwise, Rule, SeasonIs, SkillAt, StoreAt, StoreLevel, StoreShare, StoreShares, TapRule, Until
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
        case StoreShares(store, over, share, until):
            return has_room(town, store) and max(share, until) <= WHOLE and min(share, until) >= 0 and (until <= share if over else until >= share)
        case StoreLevel(store, over, level, until):
            return has_room(town, store) and min(level, until) >= 0 and (until <= level if over else until >= level)
        case SeasonIs(season):
            return SEASON in catalogue.states and season in catalogue.states[SEASON].values
        case NeedIs(state):
            return any(told.state == state and (not isinstance(rule, TapRule) or cures(town, need, catalogue.cards[rule.card])) for need, told in opened(town))
        case Otherwise():
            return True


def until_fits(town: Town, until: Until) -> bool:
    match until:
        case StoreAt(store, level):
            return store in town.plan.catalogue.shown_stores and level >= 0
        case StoreShare(store, share_bp):
            return has_room(town, store) and 0 < share_bp <= WHOLE
        case SkillAt(skill, level):
            return level > 0 and any(lift_of(effect) == skill for effect in town.plan.lifts)
