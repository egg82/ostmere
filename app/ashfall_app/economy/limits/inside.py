"""What a scene would take from inside one place, which holds a part of a store of the town's (EN21, ruling 504)."""
from dataclasses import dataclass

from ...design.scenes.moves import Held, comes_to, in_part
from ...engine.core.ids import StoreId
from ..stores import Town, amount_in


@dataclass(frozen=True)
class Inside:
    """In engine units, both as things stand."""

    there: int
    goes: int


def inside(town: Town, store: StoreId) -> Inside | None:
    """None while there is no such place, or no scene that takes from it."""
    catalogue, held = town.plan.catalogue, Held(amount_in(town.economy, store), None)
    take = catalogue.from_inside.get(store)
    there = None if take is None else in_part(take, held, catalogue.effects, town.facts)
    return None if take is None or there is None else Inside(there, -comes_to(take, held, inside=there))
