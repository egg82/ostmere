"""Who a lesson is for. The sheets say these three things only in words, so each is a table until they have a field."""
from collections.abc import Mapping

from ...design.ids import PLAYER, EffectId, PersonId, StateId
from ...engine.core.ids import CardId, SkillId

LESSONS = frozenset(CardId(name) for name in (
    "practice_combat", "practice_davy", "practice_building", "practice_wood", "practice_building_2", "practice_scav", "practice_craft",
    "practice_wayfind", "practice_mine", "practice_smith", "lesson_smith", "practice_forage", "lesson_mine_2", "practice_scribe",
    "practice_scavenge", "lesson_over"))
THE_PLAYER = frozenset({"me", "self"})
"""How a question's answers name the player."""
LEFT: Mapping[StateId, PersonId] = {StateId(state): PersonId(who) for state, who in {
    "o_build": "richard", "o_build_2": "richard", "o_wood": "lucy", "o_scav": "nest", "o_craft": "oliver", "o_wayfind": "john",
    "o_smith": "martin", "o_mine_2": "ralph"}.items()}
"""Who has the lesson where the question was left (each state's `about`)."""
SHARPER: Mapping[SkillId, tuple[EffectId, ...]] = {SkillId("arcana"): (EffectId("iv-2/r_arcana_sharper"),)}
"""What makes a skill rise faster. Other rates of the same shape make its work go faster."""


def pupil(state: StateId, value: object) -> object:
    """The person that a state's value names."""
    if value in THE_PLAYER:
        return PLAYER
    return LEFT.get(state, value) if value == "left" else value
