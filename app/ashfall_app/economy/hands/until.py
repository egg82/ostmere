"""How long a mix in the queue runs: until a store holds so much, or such a share of the room it has now, or until a skill is at a level."""
from ...engine.core.ids import StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..skills.tops import NEW, reach
from ..state import SkillAt, StoreAt, StoreShare
from ..stores import Town, amount_in, cap
from .mixes import queued_mix


def is_there(town: Town, until: StoreAt | StoreShare | SkillAt) -> bool:
    if isinstance(until, SkillAt):
        return reach(town.economy.skills.get(until.skill, NEW), town.plan.catalogue.effects).level >= until.level
    return amount_in(town.economy, until.store) >= units(town, until)


def units(town: Town, until: StoreAt | StoreShare) -> int:
    """A share is reached in whole things, as main's is: a quarter of ten with the third."""
    if isinstance(until, StoreAt):
        return until.level
    return -(-until.share_bp * (cap(town, until.store) // QUANTITY_SCALE) // 10_000) * QUANTITY_SCALE


def queued_share(town: Town) -> StoreShare | None:
    """The share that the head of the queue runs until, if it runs until one."""
    entry = queued_mix(town.economy)
    return entry.until if entry and isinstance(entry.until, StoreShare) else None


def done_turns(town: Town) -> list[tuple[StoreId, int]]:
    """What a store crosses as the head of the queue is done, as measures.Turn. A skill's level is an event already (learning.turns_at)."""
    return [(entry.until.store, units(town, entry.until)) for entry in [queued_mix(town.economy)]
            if entry and not isinstance(entry.until, SkillAt)]
