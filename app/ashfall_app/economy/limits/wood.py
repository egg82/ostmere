"""A night of wood (760): what the fires burn of it in a day and its night as they stand. Worked out as it is taken."""
from dataclasses import replace
from fractions import Fraction

from ...design.effects import Do, Effect, On, Per, StoreTarget
from ..plan import HOURS
from ..stores import DRY_WOOD, Town, acts, amounts
from .kinds import NIGHTS_OF_WOOD


def fire_burn_night(town: Town) -> Fraction:
    """What the needs for dry wood that hold now come to over a day and its night."""
    return sum((-n * (1 if e.per is Per.NIGHT else Fraction(HOURS[Per.DAY], HOURS[e.per]))
                for e in (*town.plan.even, *town.plan.nightly) if e.on is On.NEED and acts(town, e)
                for store, n in amounts(town, e) if store == DRY_WOOD), Fraction(0))


def in_dry_wood(town: Town, effect: Effect) -> Effect:
    """A take of nights of wood as the take of dry wood it is now. A burning's rate says so by its unit and an answer's
    cost by its store. All of it is what is due: what takes it stops at what is there (changes.pay, fires.py)."""
    counted = effect.unit == NIGHTS_OF_WOOD or any(isinstance(t, StoreTarget) and t.store == NIGHTS_OF_WOOD for t in effect.reaches)
    if not counted or effect.on is not On.STORE or effect.op is not Do.TAKE:
        return effect
    assert isinstance(effect.amount, Fraction)
    return replace(effect, reaches=(StoreTarget(DRY_WOOD),), unit=None, amount=effect.amount * fire_burn_night(town))
