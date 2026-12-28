"""Who a lesson is for, and what makes a skill's levels come faster."""
from collections.abc import Mapping

from ...design.catalogue import Catalogue
from ...design.effects import Effect, Meant, SkillTarget
from ...design.ids import PLAYER, StateId
from ...engine.core.ids import SkillId


def sharper_of(made: Catalogue) -> Mapping[SkillId, tuple[Effect, ...]]:
    """The rates that make each skill's levels come faster for as long as they act. One with a `head_start` is in `head_starts`."""
    out: dict[SkillId, tuple[Effect, ...]] = {}
    for effect in made.speeds:
        if effect.meant is Meant.LEARNING and effect.head_start is None:
            for target in effect.reaches:
                if isinstance(target, SkillTarget):
                    out[target.skill] = (*out.get(target.skill, ()), effect)
    return out


def head_starts(made: Catalogue) -> Mapping[SkillId, Effect]:
    """Each skill's rate that pays faster only out of hours saved past its top."""
    return {target.skill: effect for effect in made.speeds if effect.head_start is not None
            for target in effect.reaches if isinstance(target, SkillTarget)}


def pupil(made: Catalogue, state: StateId, value: object) -> object:
    """The person that a state's value names."""
    if value == "me":
        return PLAYER
    return made.left_with.get(state, value) if value == "left" else value
