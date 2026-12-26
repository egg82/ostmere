"""A night of wood (760): what the fires burn of it in a day and its night as they stand. Worked out as it is taken."""
from dataclasses import replace
from fractions import Fraction

from ...design.effects import Do, Effect, On, Per, StoreTarget
from ...engine.core.units import QUANTITY_SCALE
from ..plan import HOURS
from ..stores import DRY_WOOD, Town, acts, amounts
from .floors import spare
from .kinds import NIGHTS_OF_WOOD


def fire_burn_night(town: Town) -> Fraction:
    """What the needs for dry wood that hold now come to over a day and its night."""
    return sum((-n * (1 if e.per is Per.NIGHT else Fraction(HOURS[Per.DAY], HOURS[e.per]))
                for e in (*town.plan.even, *town.plan.nightly) if e.on is On.NEED and acts(town, e)
                for store, n in amounts(town, e) if store == DRY_WOOD), Fraction(0))


def in_dry_wood(town: Town, effect: Effect) -> Effect:
    """A take of nights of wood as the take of dry wood it is now, never more than there is. A burning's rate says so by
    its unit and an answer's cost by its store."""
    counted = effect.unit == NIGHTS_OF_WOOD or any(isinstance(t, StoreTarget) and t.store == NIGHTS_OF_WOOD for t in effect.reaches)
    if not counted or effect.on is not On.STORE or effect.op is not Do.TAKE:
        return effect
    assert isinstance(effect.amount, Fraction)
    there = Fraction(spare(town, DRY_WOOD), QUANTITY_SCALE)
    return replace(effect, reaches=(StoreTarget(DRY_WOOD),), unit=None, amount=min(effect.amount * fire_burn_night(town), there))
