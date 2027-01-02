"""The clerks who sit beside the scribes, one to a whole scribe, and the hand-hours that each adds to the day of whoever that is."""
from collections.abc import Mapping
from fractions import Fraction

from ...design.catalogue import Catalogue
from ...design.effects import CrewTarget, Do, Effect, On, Per
from ...design.ids import CrewId, PersonId
from ...design.until_change.same import Same
from ..shares import WHOLE
from ..stores import Town, acts, number_of
from .on_crew import Crews

CREW = CrewId("scribes")
SCRIBES = tuple(map(PersonId, ("kate", "prudence", "denis")))
"""Who can be one, in the order the clerks sit down. Piers only carries for them."""


_RATES: Same[tuple[Effect, ...]] = Same()


def _of_clerks(effect: Effect) -> bool:
    """Hand-hours a day for the scribes' crew, of clerks who aren't the town's people, or those that one of them can't do."""
    return effect.on is On.HOURS and effect.per is Per.DAY and effect.op is Do.ADD and effect.unit is None and effect.reaches == (CrewTarget(CREW),)


def clerk_rates(catalogue: Catalogue) -> tuple[Effect, ...]:
    return _RATES.of(catalogue, lambda: tuple(e for e in catalogue.effects.values() if _of_clerks(e)))


def whole(town: Town, days: Mapping[object, Fraction], off: frozenset[PersonId]) -> tuple[PersonId, ...]:
    """Those at work on the crew who have a whole day for it. `days`: each day that isn't everybody's."""
    crews = Crews(town)
    record = crews.records.get(CREW)
    there = () if record is None else crews.members(record, crews.here)
    return tuple(who for who in SCRIBES if who in there and who not in off and not crews.left(CREW, who) and days.get(who, WHOLE) >= WHOLE)


def clerks(town: Town) -> tuple[Fraction, ...]:
    """What each clerk in town could do in a day, the most first. What one can't do comes off the clerks of the rate before it."""
    out, last = list[Fraction](), 0
    for effect in clerk_rates(town.plan.catalogue):
        assert isinstance(effect.amount, Fraction)
        if effect.amount > 0:
            last = int(number_of(town, effect.each)) if acts(town, effect) else 0
            out += [effect.amount] * last
        elif last and acts(town, effect):
            out[-1] = max(Fraction(0), out[-1] + effect.amount)
    return tuple(sorted(out, reverse=True))
