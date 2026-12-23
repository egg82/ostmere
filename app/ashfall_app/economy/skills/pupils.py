"""Who a lesson is for, and what makes a skill's levels come faster."""
from collections.abc import Mapping

from ...design.catalogue import Catalogue
from ...design.effects import Effect, Meant, SkillTarget
from ...design.ids import PLAYER, EffectId, StateId
from ...engine.core.ids import SkillId

UNMARKED = frozenset({EffectId("iv-2/r_arcana_sharper")})
"""About levels, with no `in: learning` on the sheet yet. Without it a `speed` rate makes the work go faster."""


def sharper_of(made: Catalogue) -> Mapping[SkillId, tuple[Effect, ...]]:
    """The rates that make each skill's levels come faster. One with a `head_start` waits for E3k."""
    out: dict[SkillId, tuple[Effect, ...]] = {}
    for effect in made.speeds:
        if (effect.meant is Meant.LEARNING and effect.head_start is None) or effect.id in UNMARKED:
            for target in effect.reaches:
                if isinstance(target, SkillTarget):
                    out[target.skill] = (*out.get(target.skill, ()), effect)
    return out


def pupil(made: Catalogue, state: StateId, value: object) -> object:
    """The person that a state's value names."""
    if value == "me":
        return PLAYER
    return made.left_with.get(state, value) if value == "left" else value
